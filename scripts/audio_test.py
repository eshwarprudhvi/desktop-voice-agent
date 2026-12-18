import sounddevice as sd


def list_microphones():
    devices = sd.query_devices()

    print("\nAvailable Audio Devices:\n")

    for index, device in enumerate(devices):
        if device["max_input_channels"] > 0:
            print(f"Device ID: {index}")
            print(f"Name: {device['name']}")
            print(f"Input Channels: {device['max_input_channels']}")
            print("-" * 40)

    print("\nDefault Input Device:")
    print(sd.query_devices(kind="input"))


if __name__ == "__main__":
    list_microphones()
