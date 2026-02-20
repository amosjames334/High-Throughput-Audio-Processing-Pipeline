import torch
import numpy as np
import collections
from silero_vad import load_silero_vad

class VADIterator:
    def __init__(self, model, threshold=0.5, sampling_rate=16000, min_silence_duration_ms=100, speech_pad_ms=30):
        self.model = model
        self.threshold = threshold
        self.sampling_rate = sampling_rate
        self.min_silence_samples = sampling_rate * min_silence_duration_ms / 1000
        self.speech_pad_samples = sampling_rate * speech_pad_ms / 1000
        self.triggered = False
        self.temp_end = 0
        self.current_sample = 0

    def reset_states(self):
        self.model.reset_states()
        self.triggered = False
        self.temp_end = 0
        self.current_sample = 0

    def __call__(self, x, return_seconds=False):
        if not torch.is_tensor(x):
            try:
                x = torch.Tensor(x)
            except:
                raise TypeError("Audio cannot be casted to tensor. Cast it manually")

        window_size_samples = len(x[0]) if x.dim() == 2 else len(x)
        self.current_sample += window_size_samples

        # Run model (assuming standard Silero interface)
        speech_prob = self.model(x, self.sampling_rate).item()

        if (speech_prob >= self.threshold) and self.temp_end:
            self.temp_end = 0

        if (speech_prob >= self.threshold) and not self.triggered:
            self.triggered = True
            return {'start': self.current_sample - window_size_samples}

        if (speech_prob < self.threshold - 0.15) and self.triggered:
            if not self.temp_end:
                self.temp_end = self.current_sample
            if self.current_sample - self.temp_end < self.min_silence_samples:
                pass
            else:
                self.triggered = False
                temp_end = self.temp_end
                self.temp_end = 0
                return {'end': temp_end}

        return None

class BufferedVAD:
    def __init__(self, threshold=0.5, sample_rate=16000):
        self.sample_rate = sample_rate
        self.window_size_samples = 512
        self.frame_size_bytes = self.window_size_samples * 2 # 16-bit
        
        print("Loading Silero VAD model (Streaming Mode)...")
        try:
            self.model = load_silero_vad()
            self.iterator = VADIterator(self.model, threshold=threshold, sampling_rate=sample_rate)
        except Exception as e:
            print(f"Failed to load Silero VAD: {e}")
            raise e
            
        self.byte_buffer = b""
        self.collecting = False
        self.current_speech_segment = []

    def process_chunk(self, chunk: bytes):
        """
        Process incoming audio chunks.
        Yields complete speech segments (bytes).
        """
        self.byte_buffer += chunk
        
        while len(self.byte_buffer) >= self.frame_size_bytes:
            frame_bytes = self.byte_buffer[:self.frame_size_bytes]
            self.byte_buffer = self.byte_buffer[self.frame_size_bytes:]
            
            # Convert to float32 tensor
            audio_int16 = np.frombuffer(frame_bytes, dtype=np.int16)
            audio_float32 = audio_int16.astype(np.float32) / 32768.0
            tensor = torch.from_numpy(audio_float32)
            if tensor.ndim == 1:
                tensor = tensor.unsqueeze(0) # (1, 512)
            
            # Get VAD event
            vad_event = self.iterator(tensor)
            
            # Logic:
            # If triggered (collecting), append frame.
            # If 'start' event, start collecting (include this frame).
            # If 'end' event, finish collecting (include this frame possibly?), yield.
            
            if vad_event and 'start' in vad_event:
                print("VAD: Voice Start Detected")
                self.collecting = True
                # We might want to include some pre-roll here if we had a buffer, 
                # but for now start fresh or keep this frame.
                
            if self.collecting:
                self.current_speech_segment.append(frame_bytes)
                
                # SAFETY: Force yield if segment is too long (> 10 seconds)
                # 16000 Hz * 10s = 160,000 samples. 
                # Each chunk is 512 samples. ~312 chunks.
                if len(self.current_speech_segment) > 312:
                    print("VAD: Max segment length reached. Forcing yield.")
                    self.collecting = False
                    # Reset VAD state to avoid immediate re-trigger if possible or just cut
                    self.iterator.reset_states() 
                    
                    full_segment = b"".join(self.current_speech_segment)
                    self.current_speech_segment = []
                    yield full_segment
                
            if vad_event and 'end' in vad_event:
                print("VAD: Voice End Detected")
                self.collecting = False
                if self.current_speech_segment:
                    full_segment = b"".join(self.current_speech_segment)
                    self.current_speech_segment = []
                    yield full_segment
