from sqlalchemy import select

from app.models import Branch

STARTER_BRANCHES = [
    {"name": "Paris", "address": "10 Rue de Rivoli, 75001 Paris"},
    {"name": "Lyon", "address": "5 Place Bellecour, 69002 Lyon"},
]


def insert_starter_branches(session):
    if session.scalar(select(Branch).limit(1)) is not None:
        return
    for branch in STARTER_BRANCHES:
        session.add(Branch(name=branch["name"], address=branch["address"]))
