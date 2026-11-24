"""One context-local execution budget shared by a coordinator and its sequential specialists."""
from contextlib import contextmanager
from contextvars import ContextVar
import time

_ACTIVE=ContextVar('researchbridge_execution_budget',default=None)


class BudgetExceeded(RuntimeError):
    pass


class RunBudget:
    def __init__(self,max_models=10,max_tools=12,max_delegations=2,max_embeddings=6,seconds=90,clock=None):
        self.limits={'model_calls':max_models,'tool_calls':max_tools,'delegations':max_delegations,'embedding_calls':max_embeddings}
        if any(not isinstance(n,int) or n<0 for n in self.limits.values()) or not 0<seconds<=180:
            raise ValueError('Budget counts must be nonnegative integers; deadline must be 1-180 seconds.')
        if max_models>30 or max_tools>24 or max_delegations>4 or max_embeddings>12:raise ValueError('Budget exceeds prototype limits.')
        self.counts={k:0 for k in self.limits};self.clock=clock or time.monotonic
        self.started=self.clock();self.seconds=seconds;self.events=[]

    def timeout(self,requested=25):
        remaining=self.seconds-(self.clock()-self.started)
        if remaining<=0:raise BudgetExceeded('Shared run deadline reached.')
        return min(requested,remaining)

    def reserve(self,kind,name):
        self.timeout()
        if self.counts[kind]>=self.limits[kind]:raise BudgetExceeded('Shared '+kind+' limit reached.')
        self.counts[kind]+=1
        event={'kind':kind,'name':name,'status':'started'};self.events.append(event)
        return event

    def snapshot(self):
        return {'limits':dict(self.limits),'counts':dict(self.counts),'deadline_seconds':self.seconds,
                'elapsed_seconds':round(self.clock()-self.started,3),'events':self.events,
                'usage_notice':'Provider events retain reported usage. Missing usage is unknown, not zero. Counts/time limits are not a monetary billing cap.'}


def current_budget():return _ACTIVE.get()


@contextmanager
def budget_scope(budget):
    if _ACTIVE.get() is not None:raise ValueError('A nested coordinator cannot reset the active shared budget.')
    token=_ACTIVE.set(budget)
    try:yield budget
    finally:_ACTIVE.reset(token)


def charge_tool(name):
    budget=current_budget()
    if budget:budget.reserve('tool_calls',name)['status']='invoked'


def charge_delegation(name):
    budget=current_budget()
    if budget:
        budget.timeout()
        if budget.counts['model_calls']>=budget.limits['model_calls']:
            raise BudgetExceeded('No shared model calls remain for another specialist.')
        budget.reserve('delegations',name)['status']='invoked'
