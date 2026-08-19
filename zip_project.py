import os
import zipfile

def zipdir(path, ziph):
    # ziph is zipfile handle
    for root, dirs, files in os.walk(path):
        # Exclude directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', '.venv', 'venv', '__pycache__', '.git', '.pytest_cache', 'build', 'dist']]
        for file in files:
            if file.endswith('.zip') or file == 'zip_project.py':
                continue
            file_path = os.path.join(root, file)
            # Add file to zip
            ziph.write(file_path, os.path.relpath(file_path, os.path.join(path, '..')))

zip_filename = 'e:\\Attendance_Marker_Project.zip'
print(f"Creating zip file at {zip_filename}...")
with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
    zipdir('e:\\Attendence Marker', zipf)
print(f"Successfully created {zip_filename}. File size: {os.path.getsize(zip_filename) / (1024 * 1024):.2f} MB")
