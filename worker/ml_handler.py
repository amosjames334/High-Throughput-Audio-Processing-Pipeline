import torch
import whisper
from transformers import pipeline

class MLHandler:
    def __init__(self):
        print("Loading Whisper model...")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.whisper_model = whisper.load_model("base", device=device)
        
        print("Loading Sentiment Analysis pipeline...")
        self.sentiment_pipeline = pipeline(
            "sentiment-analysis", 
            model="distilbert-base-uncased-finetuned-sst-2-english", 
            device=0 if device == "cuda" else -1
        )
        print("Models loaded successfully.")

    def process(self, audio_path: str):
        # 1. Transcribe
        result = self.whisper_model.transcribe(audio_path)
        text = result["text"]
        
        # 2. Sentiment
        # Truncate text if too long for BERT (usually 512 tokens)
        truncated_text = text[:512]
        sentiment_result = self.sentiment_pipeline(truncated_text)[0]
        
        return {
            "transcription": text,
            "sentiment_label": sentiment_result['label'],
            "sentiment_score": sentiment_result['score']
        }

    def process_batch(self, audio_paths: list[str]):
        results = []
        # Note: True batching for Whisper requires padding/collating.
        # For this implementation, we will iterate. 
        # Ideally, we would use a batch-friendly inference like Faster-Whisper or batched transformers.
        for path in audio_paths:
            try:
                # 1. Transcribe
                res = self.whisper_model.transcribe(path)
                text = res["text"]
                
                # 2. Sentiment
                truncated_text = text[:512]
                sentiment_result = self.sentiment_pipeline(truncated_text)[0]
                
                results.append({
                    "transcription": text,
                    "sentiment_label": sentiment_result['label'],
                    "sentiment_score": sentiment_result['score'],
                    "error": None
                })
            except Exception as e:
                results.append({"error": str(e)})
        return results
