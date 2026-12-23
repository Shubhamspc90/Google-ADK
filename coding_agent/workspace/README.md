# FastAPI Todo App

A simple Todo application built with FastAPI for the backend and plain JavaScript for the frontend.

## Features
- List all todos.
- Add new todos.
- Toggle completion status (with visual strikethrough).
- Delete todos.
- Responsive and framework-free UI.

## API Endpoints
- `GET /` - Serves the frontend HTML page.
- `GET /todos` - Retrieves a list of all todos.
- `POST /todos` - Creates a new todo.
- `PATCH /todos/{todo_id}` - Updates a todo (title or completed status).
- `DELETE /todos/{todo_id}` - Deletes a todo.

## Setup
1. Clone the repository.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the App
Start the server using uvicorn:
```bash
uvicorn main:app --reload
```
Access the app at `http://127.0.0.1:8000`.

## Running Tests
Execute the tests using pytest:
```bash
pytest
```
