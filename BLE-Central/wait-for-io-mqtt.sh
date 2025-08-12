#!/bin/bash
# Wait until io.mqtt.0 is started
while ! iobroker status mqtt.0 | grep -q 'running'; do
    echo "Waiting for io.mqtt.0 to start..."
    sleep 5
done
