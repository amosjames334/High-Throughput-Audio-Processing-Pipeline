import torch
from faster_whisper import WhisperModel
from transformers import pipeline, AutoTokenizer

SENTIMENT_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"
MAX_SENTIMENT_TOKENS = 510  # 512 minus [CLS] and [SEP]

class MLHandler:
    def __init__(self):
        print("Loading Faster-Whisper model...")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        self.whisper_model = WhisperModel("base", device=device, compute_type=compute_type)
        
        print("Loading Sentiment Analysis pipeline...")
        self.sentiment_pipeline = pipeline(
            "sentiment-analysis", 
            model=SENTIMENT_MODEL, 
            device=0 if device == "cuda" else -1
        )
        self.tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL)
        print("Models loaded successfully.")

    def _truncate_to_token_limit(self, text: str) -> str:
        tokens = self.tokenizer.encode(text, add_special_tokens=False)
        if len(tokens) > MAX_SENTIMENT_TOKENS:
            tokens = tokens[:MAX_SENTIMENT_TOKENS]
        return self.tokenizer.decode(tokens, skip_special_tokens=True)

    def process(self, audio_path: str):
        segments, info = self.whisper_model.transcribe(audio_path, beam_size=5)
        text = " ".join([segment.text for segment in segments]).strip()
        
        truncated_text = self._truncate_to_token_limit(text)
        if not truncated_text:
            return {
                "transcription": "",
                "sentiment_label": "NEUTRAL",
                "sentiment_score": 0.0
            }

        sentiment_result = self.sentiment_pipeline(truncated_text)[0]
        
        return {
            "transcription": text,
            "sentiment_label": sentiment_result['label'],
            "sentiment_score": sentiment_result['score']
        }

    def process_batch(self, audio_paths: list[str]):
        results = []
        for path in audio_paths:
            try:
                segments, info = self.whisper_model.transcribe(path, beam_size=5)
                text = " ".join([segment.text for segment in segments]).strip()
                
                truncated_text = self._truncate_to_token_limit(text)
                if not truncated_text:
                    results.append({
                        "transcription": "",
                        "sentiment_label": "NEUTRAL",
                        "sentiment_score": 0.0,
                        "error": None
                    })
                    continue

                sentiment_result = self.sentiment_pipeline(truncated_text)[0]
                
                results.append({
                    "transcription": text,
                    "sentiment_label": sentiment_result['label'],
                    "sentiment_score": sentiment_result['score'],
                    "error": None
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                results.append({"error": str(e)})
        return results
