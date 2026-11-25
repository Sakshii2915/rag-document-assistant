import os
import sys
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure project root is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import fitz  # PyMuPDF
from backend.app.database.session import Base, get_db
from backend.app.main import app
from backend.app.core.config import settings

# Test database using temporary SQLite
TEST_DB_PATH = Path(tempfile.gettempdir()) / "rag_test_suite.db"
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_PATH}"

test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass


@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    yield session
    # Cleanup after test
    try:
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client_instance = TestClient(app)
    yield client_instance
    app.dependency_overrides.clear()


@pytest.fixture
def sample_pdf_path(tmp_path):
    """Creates a realistic multi-page test PDF document with PyMuPDF."""
    pdf_file = tmp_path / "sample_test_doc.pdf"
    doc = fitz.open()

    # Page 1
    page1 = doc.new_page()
    page1.insert_text(
        fitz.Point(50, 72),
        "Artificial Intelligence in Healthcare: Executive Summary\n\n"
        "Artificial Intelligence is transforming diagnostic medicine through automated computer vision "
        "and predictive clinical analytics. Machine learning algorithms can detect diabetic retinopathy "
        "and pulmonary nodules with over 94 percent sensitivity. Hospitals adopting AI have reported a 28 percent "
        "reduction in triage delay."
    )

    # Page 2
    page2 = doc.new_page()
    page2.insert_text(
        fitz.Point(50, 72),
        "Regulatory Compliance and Safety Protocols\n\n"
        "Deployment of clinical AI models requires strict compliance with HIPAA and FDA Software-as-a-Medical-Device "
        "(SaMD) guidelines. Continuous model monitoring must be maintained to prevent data drift and demographic bias. "
        "Patient consent protocols must be documented before processing biometric data."
    )

    doc.save(str(pdf_file))
    doc.close()
    return pdf_file


@pytest.fixture
def scanned_pdf_path(tmp_path):
    """Creates a PDF with blank pages (simulating a scanned image without OCR)."""
    pdf_file = tmp_path / "scanned_doc.pdf"
    doc = fitz.open()
    doc.new_page()  # blank page without text
    doc.save(str(pdf_file))
    doc.close()
    return pdf_file


@pytest.fixture
def password_pdf_path(tmp_path):
    """Creates an encrypted / password protected PDF."""
    pdf_file = tmp_path / "encrypted_doc.pdf"
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text(fitz.Point(50, 72), "Confidential financial statements.")
    # Encrypt
    doc.save(str(pdf_file), encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="secret123", owner_pw="admin123")
    doc.close()
    return pdf_file
