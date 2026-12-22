"""Forward Coinbase Advanced Trade market-trade frames to Kafka."""

import asyncio
import json
import logging
import os
import re
import signal
import subprocess

from confluent_kafka import KafkaException, Producer
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

LOG = logging.getLogger(__name__)


class CoinbaseSubscriptionError(RuntimeError):
    """Coinbase returned an error while handling the subscription."""


async def stream(producer, topic, product_id, url, on_delivery):
    delay = 1
    while True:
        try:
            async with connect(url, open_timeout=10, close_timeout=3) as socket:
                for channel in ("market_trades", "heartbeats"):
                    subscription = {"type": "subscribe", "channel": channel}
                    if channel == "market_trades":
                        subscription["product_ids"] = [product_id]
                    await socket.send(json.dumps(subscription))
                LOG.info("Connected to Coinbase and requested %s market trades and heartbeats", product_id)

                while True:
                    raw = await socket.recv(decode=False)
                    producer.poll(0)
                    try:
                        message = json.loads(raw)
                    except (ValueError, UnicodeError):
                        LOG.warning("Ignoring invalid Coinbase JSON")
                        continue
                    if not isinstance(message, dict):
                        continue
                    if message.get("type") == "error" or message.get("channel") == "error":
                        raise CoinbaseSubscriptionError(f"Coinbase subscription error: {message}")
                    channel = message.get("channel")
                    if channel == "heartbeats":
                        delay = 1
                    if channel != "market_trades":
                        continue

                    delay = 1
                    if not any(event.get("type") == "update" for event in message.get("events", [])):
                        continue
                    while True:
                        try:
                            producer.produce(topic, value=raw, on_delivery=on_delivery)
                            break
                        except BufferError:
                            # Let the Kafka queue drain before reading another frame.
                            producer.poll(0)
                            await asyncio.sleep(0.1)
                        except KafkaException as error:
                            LOG.error("Kafka rejected a trade frame: %s", error)
                            break
        except (CoinbaseSubscriptionError, OSError, asyncio.TimeoutError, WebSocketException) as error:
            LOG.warning("Coinbase connection ended (%s). Reconnecting in %ss",
                        error or "connection timeout", delay)
            producer.poll(0)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)


def producer_config():
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092")
    config = {
        "bootstrap.servers": servers,
        "client.id": "coinbase-producer",
        "enable.idempotence": True,
        "acks": "all",
        "delivery.timeout.ms": 15000,
        "queue.buffering.max.messages": 1000,
    }
    if ".servicebus.windows.net" in servers.lower():
        if not re.fullmatch(r"[a-zA-Z0-9-]+\.servicebus\.windows\.net:9093", servers):
            raise ValueError("Expected one Event Hubs namespace on port 9093")
        resource = "https://" + servers.split(":")[0]

        def oauth_token(_):
            # librdkafka calls this at startup and again before the token expires.
            try:
                result = subprocess.run(
                    ["az", "account", "get-access-token", "--resource", resource,
                     "--output", "json", "--only-show-errors"],
                    capture_output=True, check=True, timeout=15,
                )
                token = json.loads(result.stdout)
                return token["accessToken"], float(token["expires_on"])
            except (OSError, subprocess.SubprocessError, ValueError, KeyError):
                LOG.error("Cannot obtain Event Hubs token. Check Azure CLI and run az login.")
                raise RuntimeError("Azure CLI authentication failed") from None

        config.update({
            "security.protocol": "SASL_SSL",
            "sasl.mechanism": "OAUTHBEARER",
            "oauth_cb": oauth_token,
        })
    return config


async def main():
    topic = os.environ.get("KAFKA_TOPIC", "coinbase-trades")
    product_id = os.environ.get("COINBASE_PRODUCT_ID", "BTC-USD")
    url = os.environ.get("COINBASE_WS_URL", "wss://advanced-trade-ws.coinbase.com")
    producer = Producer(producer_config())
    acknowledged = 0
    failed = 0

    def on_delivery(error, message):
        nonlocal acknowledged, failed
        if error is not None:
            failed += 1
            LOG.error("Kafka delivery failed for %s: %s", message.topic(), error)
        else:
            acknowledged += 1
            if acknowledged == 1 or acknowledged % 100 == 0:
                LOG.info("Kafka acknowledged %d frames, latest at %s[%d] offset %d",
                         acknowledged, message.topic(), message.partition(), message.offset())

    task = asyncio.create_task(stream(producer, topic, product_id, url, on_delivery))
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, task.cancel)
    try:
        await task
    except asyncio.CancelledError:
        LOG.info("Stopping intake and flushing Kafka producer")
    finally:
        pending = producer.flush(15)
        if pending:
            LOG.error("Shutdown left %d Kafka frames without delivery confirmation", pending)
        LOG.info("Kafka delivery totals: %d acknowledged, %d failed, %d pending",
                 acknowledged, failed, pending)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(main())
