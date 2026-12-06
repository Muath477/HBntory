from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import open_database_session
from app.deps import get_logged_in_user, require_admin_user
from app.models import Branch

router = APIRouter()


class NewBranch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50)
    address: str = Field(min_length=1, max_length=255)


def describe_branch(branch):
    return {"id": branch.id, "name": branch.name, "address": branch.address}


@router.get("/api/branches", dependencies=[Depends(get_logged_in_user)])
def list_branches(session: Session = Depends(open_database_session)):
    branches = session.scalars(select(Branch).order_by(Branch.name))
    return [describe_branch(branch) for branch in branches]


@router.post("/api/branches", status_code=201, dependencies=[Depends(require_admin_user)])
def create_branch(new_branch: NewBranch, session: Session = Depends(open_database_session)):
    branch = Branch(name=new_branch.name, address=new_branch.address)
    session.add(branch)
    try:
        session.commit()
    except IntegrityError:
        raise HTTPException(status_code=400, detail="A branch with this name already exists.")
    return describe_branch(branch)
