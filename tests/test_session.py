import pytest
from unittest.mock import patch, MagicMock
from src.db.session import init_db, get_session

def test_init_db():
    with patch("src.db.session.SQLModel.metadata.create_all") as mock_create:
        init_db()
        mock_create.assert_called_once()

def test_get_session():
    with patch("src.db.session.engine", MagicMock()):
        gen = get_session()
        assert next(gen) is not None
