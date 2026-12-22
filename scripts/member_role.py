"""Grant or remove local editorial access at the operator's terminal, never over HTTP."""
from sqlalchemy import delete, select
from backend.app.database import open_session
from backend.app.models import Member, MemberSession

if __name__ == "__main__":
    address = input("Registered local account email: ").strip().casefold()
    action = input("Enter grant or revoke: ").strip()
    with open_session() as db:
        user = db.scalar(select(Member).where(Member.email == address))
        if not user or action not in ("grant", "revoke"):
            raise SystemExit("Unknown user or action")
        user.operator = action == "grant"
        db.execute(delete(MemberSession).where(MemberSession.member_id == user.id))
        db.commit()
        print("Local role updated. Sign in again.")
