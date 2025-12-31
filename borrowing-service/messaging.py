import pika
import json
import os
from typing import Callable


class MessageQueue:
    def __init__(self):
        self.rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")
        self.connection = None
        self.channel = None

    def connect(self):
        """Establish connection to RabbitMQ"""
        try:
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=self.rabbitmq_host)
            )
            self.channel = self.connection.channel()
            self.channel.exchange_declare(
                exchange='library_exchange',
                exchange_type='topic',
                durable=True
            )
        except Exception as e:
            print(f"Failed to connect to RabbitMQ: {e}")
            raise

    def publish_event(self, routing_key: str, message: dict):
        """Publish an event to the message queue"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                if not self.channel or self.connection.is_closed:
                    self.connect()

                self.channel.basic_publish(
                    exchange='library_exchange',
                    routing_key=routing_key,
                    body=json.dumps(message),
                    properties=pika.BasicProperties(
                        delivery_mode=2,  # make message persistent
                    )
                )
                print(f"Published event: {routing_key} with message: {message}")
                return
            except Exception as e:
                print(f"Failed to publish message (attempt {attempt+1}/{max_retries}): {e}")
                self.channel = None
                self.connection = None
                if attempt == max_retries - 1:
                    raise

    def consume_events(self, routing_key: str, callback: Callable):
        """Consume events from the message queue"""
        if not self.channel:
            self.connect()

        try:
            # Declare queue
            result = self.channel.queue_declare(queue='', exclusive=True)
            queue_name = result.method.queue

            # Bind queue to exchange
            self.channel.queue_bind(
                exchange='library_exchange',
                queue=queue_name,
                routing_key=routing_key
            )

            # Start consuming
            self.channel.basic_consume(
                queue=queue_name,
                on_message_callback=callback,
                auto_ack=True
            )

            print(f"Started consuming events with routing key: {routing_key}")
            self.channel.start_consuming()

        except Exception as e:
            print(f"Failed to consume messages: {e}")
            raise

    def close(self):
        """Close the connection"""
        if self.connection:
            self.connection.close()

