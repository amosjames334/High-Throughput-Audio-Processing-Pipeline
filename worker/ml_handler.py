"""
ML handler: NVIDIA Canary Qwen 2.5B (ASR) for speech-to-text, DistilBERT for sentiment.
Requires NeMo (nvidia/canary-qwen-2.5b) and PyTorch 2.6+.
"""
import torch
from transformers import pipeline, AutoTokenizer

# NeMo SALM (Speech-Augmented Language Model) for Canary Qwen 2.5B ASR
try:
    from nemo.collections.speechlm2.models import SALM
except ImportError as e:
    raise ImportError(
        "NeMo is required for Canary ASR. Install with: "
        'pip install "nemo_toolkit[asr,tts] @ git+https://github.com/NVIDIA/NeMo.git"'
    ) from e

CANARY_MODEL = "nvidia/canary-qwen-2.5b"
SENTIMENT_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"
MAX_SENTIMENT_TOKENS = 510  # 512 minus [CLS] and [SEP]
MAX_NEW_TOKENS = 256


class MLHandler:
    def __init__(self):
        print("Loading NVIDIA Canary Qwen 2.5B (ASR) model... (this can take 2-5 min on first run)", flush=True)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}", flush=True)
        self.asr_model = (
            SALM.from_pretrained(CANARY_MODEL)
            .bfloat16()
            .eval()
            .to(self.device)
        )
        self.audio_locator = getattr(
            self.asr_model, "audio_locator_tag", "Transcribe the following:"
        )
        print("Canary ASR model loaded.", flush=True)

        print("Loading Sentiment Analysis pipeline...", flush=True)
        self.sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model=SENTIMENT_MODEL,
            device=0 if self.device.type == "cuda" else -1,
        )
        self.tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL)
        print("Models loaded successfully (Canary ASR + Sentiment). Ready for jobs.", flush=True)

    def _truncate_to_token_limit(self, text: str) -> str:
        tokens = self.tokenizer.encode(text, add_special_tokens=False)
        if len(tokens) > MAX_SENTIMENT_TOKENS:
            tokens = tokens[:MAX_SENTIMENT_TOKENS]
        return self.tokenizer.decode(tokens, skip_special_tokens=True)

    def _transcribe_one(self, audio_path: str) -> str:
        """Run Canary ASR on a single audio file. Returns transcribed text."""
        prompt = [
            {
                "role": "user",
                "content": f"Transcribe the following: {self.audio_locator}",
                "audio": [audio_path],
            }
        ]
        with torch.inference_mode():
            output_ids = self.asr_model.generate(
                prompts=[prompt],
                max_new_tokens=MAX_NEW_TOKENS,
            )
        text = self.asr_model.tokenizer.ids_to_text(output_ids[0].cpu())
        return (text or "").strip()

    def _transcribe_batch(self, audio_paths: list[str]) -> list[str]:
        """Run Canary ASR on multiple audio files. Returns list of transcribed texts."""
        if not audio_paths:
            return []
        if len(audio_paths) == 1:
            return [self._transcribe_one(audio_paths[0])]
        prompts = [
            [
                {
                    "role": "user",
                    "content": f"Transcribe the following: {self.audio_locator}",
                    "audio": [path],
                }
            ]
            for path in audio_paths
        ]
        try:
            with torch.inference_mode():
                output_ids = self.asr_model.generate(
                    prompts=prompts,
                    max_new_tokens=MAX_NEW_TOKENS,
                )
            return [
                (self.asr_model.tokenizer.ids_to_text(oid.cpu()) or "").strip()
                for oid in output_ids
            ]
        except Exception:
            # Fallback to per-file transcription if batch API fails
            return [self._transcribe_one(p) for p in audio_paths]

    def process(self, audio_path: str):
        text = self._transcribe_one(audio_path)
        truncated_text = self._truncate_to_token_limit(text)
        if not truncated_text:
            return {
                "transcription": "",
                "sentiment_label": "NEUTRAL",
                "sentiment_score": 0.0,
            }
        sentiment_result = self.sentiment_pipeline(truncated_text)[0]
        return {
            "transcription": text,
            "sentiment_label": sentiment_result["label"],
            "sentiment_score": sentiment_result["score"],
        }

    def process_batch(self, audio_paths: list[str]):
        results = []
        try:
            texts = self._transcribe_batch(audio_paths)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return [{"error": str(e)}] * len(audio_paths)

        for text in texts:
            try:
                truncated_text = self._truncate_to_token_limit(text)
                if not truncated_text:
                    results.append({
                        "transcription": "",
                        "sentiment_label": "NEUTRAL",
                        "sentiment_score": 0.0,
                        "error": None,
                    })
                    continue
                sentiment_result = self.sentiment_pipeline(truncated_text)[0]
                results.append({
                    "transcription": text,
                    "sentiment_label": sentiment_result["label"],
                    "sentiment_score": sentiment_result["score"],
                    "error": None,
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                results.append({"error": str(e)})
        return results
