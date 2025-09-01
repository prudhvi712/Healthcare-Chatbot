# Healthcare Chatbot Deployment Guide

## Project Overview

This is an advanced healthcare chatbot built with Python, FastAPI, and SQLite. It provides health information and advice to users while maintaining user profiles and chat history. The chatbot uses the Groq Llama 3.3 70b model for advanced AI-driven medical advice.

## Features

- Health information queries with AI-powered responses (Groq Llama 3.3 70b)
- User profile management
- Chat history persistence
- Secure API with API key authentication
- Responsive web interface

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## Installation

1. Clone or download the repository

2. Navigate to the project directory:
   ```
   cd chatbot
   ```

3. Install the required dependencies:
   ```
   pip install -r backend/requirements.txt
   ```

4. Set up your API keys:
   - Create a Groq account at https://groq.com/ and get your API key
   - Copy the `.env.example` file to `.env` and replace the placeholder values with your actual API keys:
     ```
     GROQ_API_KEY=your_actual_groq_api_key_here
     API_KEY=your_chosen_api_key_for_the_app
     ```
   - Alternatively, you can set these as environment variables in your system

## Running the Application

1. Start the backend server:
   ```
   cd backend
   python main.py
   ```
   The backend server will start on port 8000 by default (or the port specified in the PORT environment variable).

2. Serve the frontend files:
   You can use any HTTP server to serve the frontend files. For example, with Python's built-in HTTP server:
   ```
   # From the project root directory
   python -m http.server 8080
   ```
   
   Note: If port 8080 is already in use, try a different port:
   ```
   python -m http.server 8081
   ```

3. Open your browser and navigate to `http://localhost:8080` (or whatever port you chose for the frontend)

## API Endpoints

- `POST /chat` - Send a message to the chatbot
- `GET /users/{user_id}` - Get user profile
- `POST /users` - Create a new user profile
- `PATCH /users/{user_id}` - Update user profile
- `GET /chat_history/{user_id}` - Get chat history for a user
- `DELETE /chat_history/{user_id}` - Clear chat history for a user

All API endpoints require the `X-API-Key` header with a valid API key.

## Environment Variables

- `GROQ_API_KEY` - Your Groq API key for AI features
- `API_KEY` - API key for securing the backend endpoints
- `PORT` - Port for the backend server (default: 8000)

## Notes

- Without a valid GROQ_API_KEY, the chatbot will fall back to keyword-based responses
- For production deployment, consider using a proper web server like Nginx or Apache for serving the frontend files
- For production deployment, consider using a process manager like PM2 or systemd to keep the backend server running
- Always use strong, unique API keys in production
- Regularly update dependencies to ensure security
