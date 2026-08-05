from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Todo(BaseModel):
    id: int
    title: str
    done: bool = False


class TodoUpdate(BaseModel):
    title: str


todos: list[Todo] = []
next_id = 1


@app.get("/ping")
def ping():
    return "pong"


@app.get("/todos")
def list_todos():
    return todos


@app.post("/todos")
def create_todo(title: str):
    global next_id
    todo = Todo(id=next_id, title=title)
    todos.append(todo)
    next_id += 1
    return todo


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    for todo in todos:
        if todo.id == todo_id:
            return todo
    raise HTTPException(status_code=404, detail="Todo not found")


@app.patch("/todos/{todo_id}")
def update_todo(todo_id: int, update: TodoUpdate):
    for todo in todos:
        if todo.id == todo_id:
            todo.title = update.title
            return todo
    raise HTTPException(status_code=404, detail="Todo not found")


@app.put("/todos/{todo_id}/complete")
def complete_todo(todo_id: int):
    for todo in todos:
        if todo.id == todo_id:
            todo.done = True
            return todo
    raise HTTPException(status_code=404, detail="Todo not found")


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    for index, todo in enumerate(todos):
        if todo.id == todo_id:
            return todos.pop(index)
    raise HTTPException(status_code=404, detail="Todo not found")
