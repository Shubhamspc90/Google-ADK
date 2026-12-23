from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
from typing import List, Optional

# Base directory relative to this file
BASE_DIR = Path(__file__).parent

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# In-memory database
todos = {}
todo_id_counter = 1

class Todo(BaseModel):
    id: Optional[int] = None
    title: str
    description: Optional[str] = ""
    completed: bool = False

class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None

@app.get("/")
async def read_index():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/todos", response_model=List[Todo])
async def get_todos():
    return list(todos.values())

@app.post("/todos", response_model=Todo)
async def create_todo(todo: Todo):
    global todo_id_counter
    todo.id = todo_id_counter
    todos[todo_id_counter] = todo
    todo_id_counter += 1
    return todo

@app.patch("/todos/{todo_id}", response_model=Todo)
async def update_todo(todo_id: int, update: TodoUpdate):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    todo = todos[todo_id]
    if update.title is not None:
        todo.title = update.title
    if update.description is not None:
        todo.description = update.description
    if update.completed is not None:
        todo.completed = update.completed
    
    todos[todo_id] = todo
    return todo

@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos[todo_id]
    return {"message": "Todo deleted"}