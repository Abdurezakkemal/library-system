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


def handle_library_events(ch, method, properties, body):
    """Handle all library events and simulate notifications"""
    try:
        message = json.loads(body)
        event_type = method.routing_key

        if event_type == 'book.borrowed':
            borrowing_id = message.get('borrowing_id')
            user_id = message.get('user_id')
            book_id = message.get('book_id')
            timestamp = message.get('timestamp')

            # Simulate email/SMS notification
            print("📧 NOTIFICATION: Book Borrowed")
            print(f"   Borrowing ID: {borrowing_id}")
            print(f"   User ID: {user_id}")
            print(f"   Book ID: {book_id}")
            print(f"   Timestamp: {timestamp}")
            print(f"   Message: User {user_id} has borrowed book {book_id}")
            print("   -> Email sent to user about borrowing confirmation")
            print("   -> SMS sent to librarian about book availability update")
            print("-" * 60)

        elif event_type == 'book.returned':
            borrowing_id = message.get('borrowing_id')
            user_id = message.get('user_id')
            book_id = message.get('book_id')
            timestamp = message.get('timestamp')

            # Simulate email/SMS notification
            print("📧 NOTIFICATION: Book Returned")
            print(f"   Borrowing ID: {borrowing_id}")
            print(f"   User ID: {user_id}")
            print(f"   Book ID: {book_id}")
            print(f"   Timestamp: {timestamp}")
            print(f"   Message: User {user_id} has returned book {book_id}")
            print("   -> Email sent to user about successful return")
            print("   -> SMS sent to librarian about book availability update")
            print("-" * 60)

        else:
            print(f"⚠️  UNKNOWN EVENT TYPE: {event_type}")
            print(f"   Message: {message}")
            print("-" * 60)

    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON message: {e}")
        print(f"   Raw body: {body}")
    except Exception as e:
        print(f"❌ Error handling message: {e}")
        print(f"   Raw body: {body}")

