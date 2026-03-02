"""
Cleanup utilities — temporary audio deletion and session data cleanup.
"""
import os
import glob


def delete_temp_audio(temp_dir):
    """
    Delete all temporary audio files from the temp directory.

    Args:
        temp_dir: Path to temporary audio directory

    Returns:
        int: Number of files deleted
    """
    if not os.path.exists(temp_dir):
        return 0

    deleted = 0
    audio_extensions = ['*.wav', '*.mp3', '*.ogg', '*.webm', '*.flac']

    for ext in audio_extensions:
        for filepath in glob.glob(os.path.join(temp_dir, ext)):
            try:
                os.remove(filepath)
                deleted += 1
            except OSError:
                pass

    return deleted


def cleanup_session_files(session_id, temp_dir, keep_pdf=True):
    """
    Clean up all temporary files for a specific session.

    Args:
        session_id: Session UUID
        temp_dir: Temporary files directory
        keep_pdf: Whether to keep the generated PDF

    Returns:
        dict: Cleanup report
    """
    deleted_files = 0
    errors = []

    # Delete session-specific temp files
    session_pattern = os.path.join(temp_dir, f'{session_id}_*')
    for filepath in glob.glob(session_pattern):
        try:
            os.remove(filepath)
            deleted_files += 1
        except OSError as e:
            errors.append(str(e))

    return {
        'session_id': session_id,
        'deleted_files': deleted_files,
        'errors': errors,
    }
