"""
KayaSparsha — Base Agent
Thread-safe base class for all agents in the multi-agent orchestrator.
"""
import threading
from datetime import datetime
from enum import Enum


class AgentStatus(str, Enum):
    IDLE    = 'idle'
    RUNNING = 'running'
    SUCCESS = 'success'
    ERROR   = 'error'


class BaseAgent:
    """
    Common interface for Research, Content, Media, and Publisher agents.
    Each agent runs its work in the calling thread (orchestrator decides threading).
    """

    def __init__(self, name: str):
        self.name         = name
        self.status       = AgentStatus.IDLE
        self.current_task = ''
        self.last_output  = ''
        self.last_run_at: datetime | None = None
        self.run_count    = 0
        self.error: Exception | None = None
        self._lock        = threading.Lock()

    # ── State helpers (thread-safe) ───────────────────────────────────────────

    def _set(self, status: AgentStatus, task: str = '', output: str = ''):
        with self._lock:
            self.status       = status
            self.current_task = task
            if output:
                self.last_output = output
            if status in (AgentStatus.SUCCESS, AgentStatus.ERROR):
                self.last_run_at = datetime.now()
                self.run_count  += 1

    def _running(self, task: str):
        self._set(AgentStatus.RUNNING, task)

    def _done(self, output: str = ''):
        self._set(AgentStatus.SUCCESS, 'Done', output)
        self.error = None

    def _fail(self, exc: Exception):
        self._set(AgentStatus.ERROR, f'Error: {exc}')
        self.error = exc

    # ── Public interface ──────────────────────────────────────────────────────

    def run(self, run_id: int, **kwargs):
        """Override in each subclass. Must call _running() / _done() / _fail()."""
        raise NotImplementedError

    def report(self) -> dict:
        """Snapshot for the dashboard (safe to call from any thread)."""
        with self._lock:
            return {
                'name':       self.name,
                'status':     self.status.value,
                'task':       self.current_task,
                'output':     self.last_output[-200:] if self.last_output else '',
                'last_run':   self.last_run_at.strftime('%H:%M:%S') if self.last_run_at else 'never',
                'run_count':  self.run_count,
                'error':      str(self.error) if self.error else None,
            }
