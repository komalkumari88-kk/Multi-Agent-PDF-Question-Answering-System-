import inspect
import logging
import uvicorn
from starlette.applications import Starlette

from a2a.helpers import (
    get_message_text,
    new_task_from_user_message,
    new_text_message,
    new_text_part,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    TaskState,
)

logger = logging.getLogger(__name__)


class GenericAgentExecutor(AgentExecutor):
    """Reusable A2A AgentExecutor that wraps a sync or async Python function."""

    def __init__(self, function):
        self.function = function

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        user_input = (
            get_message_text(context.message)
            if context.message
            else context.get_user_input()
        )
        task = context.current_task
        if not task:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)
        try:
            await updater.update_status(
                TaskState.TASK_STATE_WORKING,
                new_text_message(
                    "Processing task...",
                    context_id=task.context_id,
                    task_id=task.id,
                ),
            )
            result = self.function(user_input)
            if inspect.isawaitable(result):
                result = await result

            await updater.add_artifact(
                [new_text_part(str(result))],
                name="result",
            )
            await updater.complete()
        except Exception as exc:
            logger.exception("Error executing agent function")
            await updater.update_status(
                TaskState.TASK_STATE_FAILED,
                new_text_message(
                    f"Error: {exc}",
                    context_id=task.context_id,
                    task_id=task.id,
                ),
            )

    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        raise NotImplementedError("Task cancellation is not supported.")


def create_agent_app(
    name: str,
    description: str,
    skill_id: str,
    skill_description: str,
    port: int,
    function,
    host: str = "127.0.0.1",
) -> Starlette:
    """Build the Starlette ASGI application for an A2A agent."""
    skill = AgentSkill(
        id=skill_id,
        name=name,
        description=skill_description,
        tags=[skill_id],
    )
    agent_card = AgentCard(
        name=name,
        description=description,
        version="1.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        skills=[skill],
        supported_interfaces=[
            AgentInterface(
                url=f"http://{host}:{port}/",
                protocol_binding="JSONRPC",
                protocol_version="1.0",
            )
        ],
    )

    task_store = InMemoryTaskStore()
    request_handler = DefaultRequestHandler(
        agent_executor=GenericAgentExecutor(function),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card=agent_card) + create_jsonrpc_routes(
        request_handler=request_handler,
        rpc_url="/",
        enable_v0_3_compat=True,
    )
    return Starlette(routes=routes)


def run_agent(
    name: str,
    description: str,
    skill_id: str,
    skill_description: str,
    port: int,
    function,
    host: str = "127.0.0.1",
) -> None:
    """Create and run an A2A-compliant HTTP server for an agent."""
    app = create_agent_app(
        name=name,
        description=description,
        skill_id=skill_id,
        skill_description=skill_description,
        port=port,
        function=function,
        host=host,
    )
    print(f"{name} starting on port {port}")
    uvicorn.run(app, host=host, port=port)
