"""Asynchronous Message Broker with Dead Letter Queue (DLQ).
Implements Enterprise Integration Patterns (EIP) as detailed in Book 2."""

from __future__ import annotations
import asyncio
from typing import Dict, List, Callable, Awaitable, Optional
from agents.base import AgentMessage


class AsyncMessageBroker:
    """Asynchronous topic-based message exchange with queues and dead-letter handling."""

    def __init__(self, max_retries: int = 3):
        self.topics: Dict[str, List[asyncio.Queue[AgentMessage]]] = {}
        self.dead_letter_queue: asyncio.Queue[AgentMessage] = asyncio.Queue()
        self.max_retries = max_retries
        self.processed_messages: List[AgentMessage] = []
        self._running = False

    def subscribe(self, topic: str) -> asyncio.Queue[AgentMessage]:
        """Subscribe a worker or agent queue to a topic."""
        if topic not in self.topics:
            self.topics[topic] = []
        queue: asyncio.Queue[AgentMessage] = asyncio.Queue()
        self.topics[topic].append(queue)
        return queue

    async def publish(self, topic: str, message: AgentMessage) -> None:
        """Publish a message to all queues bound to the given topic (Fanout/Pub-Sub)."""
        queues = self.topics.get(topic, [])
        for q in queues:
            await q.put(message)

    async def process_with_retry(
        self,
        queue: asyncio.Queue[AgentMessage],
        handler: Callable[[AgentMessage], Awaitable[None]]
    ) -> None:
        """Consumes a message from queue, invokes handler, and routes poison messages to DLQ."""
        msg = await queue.get()
        try:
            await handler(msg)
            self.processed_messages.append(msg)
            queue.task_done()
        except Exception as e:
            msg.retry_count += 1
            if msg.retry_count <= self.max_retries:
                # Re-queue for retry (simulating delayed backoff)
                await queue.put(msg)
            else:
                # Dead-letter the message
                msg.metadata["dlq_reason"] = f"Exceeded max retries: {str(e)}"
                await self.dead_letter_queue.put(msg)
            queue.task_done()
