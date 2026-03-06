import os
import re
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')
TEMPLATES_DIR = os.path.join(FRONTEND_DIR, 'templates')
PUBLIC_DIR = os.path.join(FRONTEND_DIR, 'public')

def init_public():
    if os.path.exists(PUBLIC_DIR):
        shutil.rmtree(PUBLIC_DIR)
    os.makedirs(PUBLIC_DIR)
    # copy static
    shutil.copytree(os.path.join(FRONTEND_DIR, 'static'), os.path.join(PUBLIC_DIR, 'static'))

def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def process_template(template_name, output_path, depth=0):
    base_html = read_file(os.path.join(TEMPLATES_DIR, 'base.html'))
    child_html = read_file(os.path.join(TEMPLATES_DIR, template_name))

    # Extract child blocks
    blocks = {}
    for match in re.finditer(r'{%\s*block\s+(\w+)\s*%}(.*?){%\s*endblock\s*%}', child_html, re.DOTALL):
        blocks[match.group(1)] = match.group(2)

    # Inject into base
    result = base_html
    for match in re.finditer(r'{%\s*block\s+(\w+)\s*%}(.*?){%\s*endblock\s*%}', base_html, re.DOTALL):
        block_name = match.group(1)
        replacement = blocks.get(block_name, match.group(2))
        result = result.replace(match.group(0), replacement)

    # Fix paths
    prefix = '../' * depth
    if depth == 0:
        prefix = './'
    
    # Replace url_for('static', filename='...')
    result = re.sub(r'\{\{\s*url_for\(\'static\',\s*filename=\'(.*?)\'\)\s*\}\}', rf'{prefix}static/\1', result)
    
    # Replace specific variables
    result = result.replace('{{ exam_id }}', '')
    result = result.replace('{{ session_id }}', '')
    
    write_file(os.path.join(PUBLIC_DIR, output_path), result)

if __name__ == '__main__':
    init_public()
    process_template('student_home.html', 'index.html', 0)
    process_template('examiner.html', 'examiner/index.html', 1)
    process_template('exam.html', 'exam/index.html', 1)
    print("Static build complete.")
