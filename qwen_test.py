import sys
import time
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "Qwen/Qwen2.5-VL-3B-Instruct"
IMAGE = r"dataset\flat\product 3\back.jpeg"

PROMPT = """Extract the mandatory Indian Legal Metrology declarations from this product label photo.
Return ONLY a JSON object with these keys (use null if not found):
{
  "mrp": "amount in rupees",
  "net_quantity": "value with unit",
  "manufacture_date": "date or code",
  "best_before": "date or relative",
  "country_of_origin": "country",
  "manufacturer": "company name and address",
  "consumer_care_phone": "phone",
  "consumer_care_email": "email",
  "unit_sale_price": "price per unit",
  "batch_number": "batch code"
}
Read carefully even if text is small, low-contrast or blurry."""

t0 = time.time()
import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor

print(f"Loading {MODEL} in bfloat16 on CPU...")
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    MODEL, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True
)
model.eval()
processor = AutoProcessor.from_pretrained(MODEL)
print(f"Model loaded in {time.time()-t0:.0f}s")

from qwen_vl_utils import process_vision_info
messages = [{
    "role": "user",
    "content": [
        {"type": "image", "image": f"file://{IMAGE}"},
        {"type": "text", "text": PROMPT},
    ],
}]
text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
image_inputs, _ = process_vision_info(messages)
inputs = processor(text=[text], images=image_inputs, return_tensors="pt")

t1 = time.time()
with torch.no_grad():
    out = model.generate(**inputs, max_new_tokens=400, do_sample=False)
resp = processor.batch_decode(out[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
print(f"Generated in {time.time()-t1:.0f}s")
print("=" * 60)
print(resp)
