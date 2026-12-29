
from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq

model_id = "CohereLabs/cohere-transcribe-2.0-nano"

print("Downloading processor...")
processor = AutoProcessor.from_pretrained(model_id)

print("Downloading model...")
model = AutoModelForSpeechSeq2Seq.from_pretrained(
    model_id
)

# Save everything locally
save_path = "./models/cohere-transcribe-2.0-nano"

processor.save_pretrained(save_path)
model.save_pretrained(save_path)

print("Model downloaded successfully!")
print("Saved at:", save_path)
