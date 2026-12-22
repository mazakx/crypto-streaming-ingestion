# Streaming Coinbase trades into Azure Databricks

```text
Coinbase WebSocket
        ↓
Python Producer
        ↓
Azure Event Hubs
        ↓
Databricks Structured Streaming
        ↓
Bronze Delta Table (ADLS Gen2)
```

## Project goals

I originally started this project to learn Apache Kafka. I wanted enough hands-on experience to feel confident talking about it and to understand its use case.

Building this project taught me Kafka architecture from producers to brokers and consumers. I haven't gone into enough depth to feel comfortable to claim Kafka as a skill of mine, but it's no longer the black box it used to be. When I started looking at hosting the Kafka broker on an Azure VM, I realised part of my motivation for doing that was simply to say I'd used Kafka.

That led me to look at managed services such as Amazon Kinesis Data Streams, Azure Event Hubs and Google Cloud Pub/Sub. They work differently, but each could fill the role the Kafka broker played in this pipeline. The Python producer sends messages to the service, which holds them until Databricks is ready to read them, subject to its retention period.

Most of my Databricks experience has been with batch pipelines. What I really wanted to learn was how to take a live feed of Bitcoin trades from Coinbase and land it in a Bronze Delta table. Event Hubs made that straightforward because I could use the Kafka client I'd already set up in Python and the Kafka connector built into Azure Databricks without having to run a broker myself.

This was the original motivation for my separate Azure Databricks Security Reference Architecture (SRA) project. That project provides the workspace, networking, compute and storage. This repository covers the journey from Coinbase to the Bronze table.


## Architecture decisions

### Move from local Kafka to Azure Event Hubs

The local broker was only reachable from my laptop. With Event Hubs, I could allow the producer to connect from my home IP address while Databricks connected through a private endpoint in the existing Azure network.

### Keep the producer on my laptop

Running the producer locally was enough for the time I spent testing the pipeline. The trade-off is that collection stops when the laptop sleeps or the script exits. Event Hubs can retain messages it has received, but it can't recover trades the producer missed while disconnected.

### Stop at Bronze

I kept the original Coinbase JSON alongside the message key, partition, offset and timestamps. That made it easy to compare what Coinbase sent with what landed in Delta. I already work with data modelling and transformations regularly, so I left Silver and Gold outside the scope of this project.

## Results

The Bronze table held 17,328 messages across two partitions when I ran the final checks. I found no duplicate combinations of topic, partition and offset. A single Coinbase message can contain several trades, so this count measures messages.

## Discoveries along the way

### Defining a stream doesn't start it

One question I had was whether the DataFrame was filling up with trades while I worked through the notebook. The messages were accumulating in Event Hubs. The DataFrames described what to read and how to transform it. Starting the streaming write put that plan into action.

### Offsets only make sense within a partition

Both partitions had a message at offset zero. Seeing that in the data helped explain why I needed the partition as well as the offset when checking for duplicates. Spark records its progress in a checkpoint so it can resume when the query restarts.

### One managed identity can serve two purposes

The existing Databricks Access Connector already had a managed identity for storage access. I reused that identity and granted it permission to read from the Event Hub. Unity Catalog still needed a separate service credential because the Kafka connector couldn't use the existing storage credential.

## How I used AI

I used AI extensively to write the producer, work through the Terraform configuration and troubleshoot the connections between services. My main takeaway here is familiarity with Kafka architecture, streaming in Databricks and the infrastructure behind a Databricks SRA deployment.
