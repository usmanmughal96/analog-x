"""Vercel ASGI entrypoint for the ANALOG-X FastAPI service."""
from backend.app import app, WRITE_API_KEY
from backend.integrated_data_api import install_integrated_data_api
install_integrated_data_api(app)
