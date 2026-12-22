"""Add HNSW cosine similarity index on document_embeddings.embedding

Revision ID: 002_add_hnsw_index
Revises: 001_initial_schema
Create Date: 2026-12-23
"""
from typing import Sequence, Union
from alembic import op

revision: str = "002_add_hnsw_index"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_embeddings_hnsw_cosine "
        "ON document_embeddings USING hnsw (embedding vector_cosine_ops);"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_document_embeddings_hnsw_cosine;")
