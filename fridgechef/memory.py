from contextlib import contextmanager
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

def thread_config(thread_id:str)->dict:
    return {"configurable":{"thread_id":thread_id}}

@contextmanager
def open_checkpointer(db_path:Path):
    db_path.parent.mkdir(parents=True,exist_ok=True)
    with SqliteSaver.from_conn_string(str(db_path)) as saver:
        yield saver