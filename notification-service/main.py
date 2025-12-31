#!/usr/bin/env python3
"""
Notification Service - Event-Driven Library System

This service consumes all library events from RabbitMQ and simulates
sending notifications (email/SMS) by logging them to the console.
"""

import time
import signal
import sys
from messaging import MessageQueue, handle_library_events


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    print("\n🛑 Shutting down notification service...")
    sys.exit(0)


def main():
    """Main function to run the notification service"""
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    print("🚀 Starting Notification Service...")
    print("📡 Listening for library events...")
    print("=" * 60)

    mq = MessageQueue()

    while True:
        try:
            # Connect and start consuming all library events
            mq.connect()
            mq.consume_events('library.#', handle_library_events)

        except KeyboardInterrupt:
            print("\n🛑 Service interrupted by user")
            break
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            print("🔄 Retrying in 5 seconds...")
            time.sleep(5)
            continue

    mq.close()
    print("✅ Notification service stopped")


if __name__ == "__main__":
    main()

