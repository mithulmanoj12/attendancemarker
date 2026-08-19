from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches

def create_toc_document():
    doc = Document()

    # Title
    title = doc.add_heading('TABLE OF CONTENTS', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    toc_data = [
        ("CHAPTER 1", "INTRODUCTION"),
        ("1.1", "Project Overview"),
        ("1.2", "Objectives"),
        ("1.3", "Scope of the Project"),
        
        ("CHAPTER 2", "SUSTAINABLE DEVELOPMENT GOAL"),
        ("2.1", "Overview of Sustainable Development Goal"),
        ("2.2", "Selected SDG(s)"),
        ("2.3", "Problem Addressed"),
        ("2.4", "Contribution of the Proposed Project towards the SDG(s)"),
        ("2.5", "Expected Social and Environmental Impact"),
        
        ("CHAPTER 3", "REQUIREMENT ANALYSIS"),
        ("3.1", "Existing System"),
        ("3.2", "Proposed System"),
        ("3.3", "Feasibility Study"),
        ("3.3.1", "Economical Feasibility"),
        ("3.3.2", "Technical Feasibility"),
        ("3.3.3", "Behavioral Feasibility"),
        
        ("CHAPTER 4", "SYSTEM SPECIFICATION"),
        ("4.1", "Software and Hardware Requirements"),
        ("4.2", "Functional Specifications"),
        ("4.3", "Tools and Platforms Used"),
        
        ("CHAPTER 5", "SYSTEM DESIGN"),
        ("5.1", "Module Description"),
        ("5.2", "Data Design"),
        ("5.3", "Procedural Design"),
        ("5.3.1", "Use Case Design"),
        ("5.3.2", "Activity Diagram"),
        ("5.4", "User Interface Design"),
        
        ("CHAPTER 6", "SYSTEM TESTING"),
        ("6.1", "Testing Overview"),
        ("6.2", "Test Plan"),
        ("6.2.1", "Unit Testing"),
        ("6.2.2", "Integration Testing"),
        ("6.2.3", "Validation Testing"),
        ("6.2.4", "User Acceptance Testing"),
        ("6.3", "Test Results and Analysis"),
        
        ("CHAPTER 7", "SYSTEM IMPLEMENTATION"),
        ("7.1", "Implementation Overview"),
        ("7.2", "Implementation Procedure"),
        ("7.2.1", "User Training"),
        ("7.2.2", "System Maintenance"),
        ("7.3", "Implementation Results"),
        
        ("CHAPTER 8", "PROJECT OUTCOMES AND RESULTS"),
        ("8.1", "Project Outcomes and Achievements of Objectives"),
        ("8.2", "SDG Impact"),
        
        ("CHAPTER 9", "CONCLUSION AND FUTURE SCOPE"),
        ("9.1", "Limitations"),
        ("9.2", "Future Scope"),
        ("9.3", "Conclusion"),
        
        ("CHAPTER 10", "BIBLIOGRAPHY"),
        
        ("CHAPTER 11", "APPENDIX"),
        ("11.1", "Sample Code"),
        ("11.2", "Screenshots"),
        ("11.3", "Git Logs")
    ]

    # Add a table to format TOC like the image (Chapter, Title, Page No.)
    table = doc.add_table(rows=1, cols=3)
    table.autofit = False
    
    # Set column widths roughly
    widths = [Inches(1.5), Inches(4.0), Inches(1.0)]
    for i in range(3):
        table.columns[i].width = widths[i]

    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'CHAPTER'
    hdr_cells[1].text = 'TITLE'
    hdr_cells[2].text = 'PAGE NO.'

    for cell in hdr_cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    for chapter, title in toc_data:
        row_cells = table.add_row().cells
        row_cells[0].text = chapter
        
        if chapter.startswith("CHAPTER"):
            # Make it bold
            row_cells[1].text = title
            for cell in (row_cells[0], row_cells[1]):
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True
        else:
            # Check depth for indentation
            depth = len(chapter.split('.')) - 1
            indent = "    " * (depth - 1)
            row_cells[1].text = indent + title

    doc.add_page_break()

    # Generate document structure based on the project for them to fill in
    doc.add_heading('AI-Based Classroom Attendance System - Project Documentation', 0)

    for chapter, title in toc_data:
        if chapter.startswith("CHAPTER"):
            doc.add_heading(f'{chapter}: {title}', level=1)
        else:
            depth = len(chapter.split('.'))
            doc.add_heading(f'{chapter} {title}', level=depth)
        
        # Add project-specific placeholders
        if "Project Overview" in title:
            doc.add_paragraph("This project is a cloud-hosted, AI-powered classroom attendance system. It allows teachers to capture attendance seamlessly using a webcam or smartphone camera.")
        elif "Objectives" in title:
            doc.add_paragraph("1. Automate attendance tracking.\n2. Reduce manual overhead for teachers.\n3. Ensure high accuracy and prevent proxy attendance.")
        elif "Scope" in title:
            doc.add_paragraph("The scope includes a teacher dashboard, real-time facial recognition, student face registration, and Excel export functionality. It does not include student-facing portals.")
        elif "Software and Hardware Requirements" in title:
            doc.add_paragraph("Software:\n- Frontend: React (with Tailwind CSS)\n- Backend: Python (FastAPI)\n- Database: PostgreSQL\n- AI: OpenCV, dlib (face_recognition)\n\nHardware:\n- Webcam or IP Camera (Smartphone)\n- Server/Cloud deployment")
        elif "Data Design" in title:
            doc.add_paragraph("Key entities include Teachers, Students, Subjects, Class Slots, Attendance Sessions, and Records.")
        else:
            doc.add_paragraph("[Enter content here]")

    doc.save("Project_Report_TOC.docx")
    print("Word document generated successfully at Project_Report_TOC.docx!")

if __name__ == "__main__":
    create_toc_document()
