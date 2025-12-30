import sounddevice as sd

print("----AUDIO DEVICES FOUND-----")
print(sd.query_devices())
print("\n-----Default Input Device-----")
print(sd.query_devices(kind='input'))