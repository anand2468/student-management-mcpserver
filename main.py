"""
FastMCP — Student management

Run from the repository root:
    uv run fastmcp_students_server.py

This example creates a small in-memory student database and exposes
CRUD operations as MCP tools and a dynamic resource `student://{roll}`.
"""
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any
from threading import Lock

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("StudentMCP", json_response=True)

_lock = Lock()

@dataclass
class Student:
    roll: int
    name: str
    branch: str
    marks: Dict[str, int]

# simple in-memory "DB"
_STUDENTS: Dict[int, Student] = {
    1: Student(roll = 1, name ="anand", branch="Aiml", marks={'tel':10, 'hindi':10, 'maths':10}),
    2: Student(roll = 2, name ="badri", branch="mtech", marks={'tel':20, 'hindi':25, 'maths':20}),
}

# --- helpers ---

def _student_exists(roll: int) -> bool:
    return roll in _STUDENTS

# --- tools (CRUD operations) ---

@mcp.tool()
def create_student(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Create a student.

    Expected payload keys: roll (int), name (str), branch (str), marks (dict)
    Returns the created student dict or raises a ValueError on duplicate roll.
    """
    required = {"roll", "name", "branch", "marks"}
    if not required.issubset(set(payload.keys())):
        raise ValueError(f"Missing fields, required: {sorted(required)}")

    roll = int(payload["roll"])
    with _lock:
        if _student_exists(roll):
            raise ValueError(f"Student with roll {roll} already exists")
        student = Student(
            roll=roll,
            name=str(payload["name"]),
            branch=str(payload["branch"]),
            marks=dict(payload["marks"]),
        )
        _STUDENTS[roll] = student
    return asdict(student)


@mcp.tool()
def get_student(roll: int) -> Optional[Dict[str, Any]]:
    """Retrieve a student by roll number."""
    roll = int(roll)
    student = _STUDENTS.get(roll)
    return asdict(student) if student else None


@mcp.tool()
def update_student(roll: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Update fields of a student. `updates` may contain name, branch or marks."""
    roll = int(roll)
    with _lock:
        if not _student_exists(roll):
            raise ValueError(f"Student with roll {roll} not found")
        student = _STUDENTS[roll]
        if "name" in updates:
            student.name = str(updates["name"])
        if "branch" in updates:
            student.branch = str(updates["branch"])
        if "marks" in updates:
            student.marks = dict(updates["marks"])
        _STUDENTS[roll] = student
    return asdict(student)


@mcp.tool()
def delete_student(roll: int) -> bool:
    """Delete a student by roll. Returns True if deleted, False if not found."""
    roll = int(roll)
    with _lock:
        if _student_exists(roll):
            del _STUDENTS[roll]
            return True
    return False


@mcp.tool()
def list_students(branch: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all students. Optionally filter by branch."""
    if branch is None:
        return [asdict(s) for s in _STUDENTS.values()]
    return [asdict(s) for s in _STUDENTS.values() if s.branch.lower() == branch.lower()]


# --- dynamic resource: student://{roll} ---

@mcp.resource("student://{roll}")
def student_resource(roll: int) -> Optional[Dict[str, Any]]:
    """Resource-style access to a student by roll number.

    Example resource URI: student://101
    """
    return get_student(int(roll))


# --- small prompt helper (optional) ---

@mcp.prompt()
def student_summary(roll: int) -> str:
    """Return a short summary prompt for a student (useful for chat integrations)."""
    s = get_student(int(roll))
    if not s:
        return f"No student found with roll {roll}."
    marks = ", ".join(f"{k}:{v}" for k, v in s["marks"].items())
    return f"Student {s['name']} (roll {s['roll']}) from {s['branch']}. Marks: {marks}."


# --- preload some sample students ---
with _lock:
    _STUDENTS[101] = Student(roll=101, name="Alice", branch="CSE", marks={"Math": 95, "CS": 88})
    _STUDENTS[102] = Student(roll=102, name="Bob", branch="ECE", marks={"Math": 82, "Circuits": 79})


if __name__ == "__main__":
    mcp.run()

