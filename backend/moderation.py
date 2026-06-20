from transformers import (
    pipeline,
    M2M100ForConditionalGeneration,
    M2M100Tokenizer,
    CLIPProcessor,
    CLIPModel
)
from langdetect import detect
from PIL import Image
import torch


# ---------- TRANSLATION MODEL ----------
m2m_tokenizer = M2M100Tokenizer.from_pretrained("facebook/m2m100_418M")
m2m_model = M2M100ForConditionalGeneration.from_pretrained("facebook/m2m100_418M")


# ---------- TOXIC TEXT MODEL ----------
toxicity_model = pipeline(
    "text-classification",
    model="unitary/toxic-bert",
    return_all_scores=True
)


# ---------- CLIP IMAGE MODEL ----------
clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")

labels = ["nudity", "violence", "hate symbol", "weapon", "non-harmful"]


# ---------- TRANSLATE FUNCTION ----------
def translate_to_en(text: str) -> str:
    try:
        src = detect(text)
    except:
        src = "en"

    if src == "en":
        return text

    m2m_tokenizer.src_lang = src
    encoded = m2m_tokenizer(text, return_tensors="pt")

    generated = m2m_model.generate(
        **encoded,
        forced_bos_token_id=m2m_tokenizer.get_lang_id("en")
    )

    return m2m_tokenizer.batch_decode(generated, skip_special_tokens=True)[0]


# ---------- TEXT MODERATION (FIXED) ----------
def moderate_text(text: str, threshold: float = 0.6):
    try:
        en_text = translate_to_en(text)

        result = toxicity_model(en_text)

        # new transformers sometimes return nested list
        if isinstance(result, list) and len(result) > 0 and isinstance(result[0], list):
            result = result[0]

        toxic_score = 0.0

        for r in result:
            label = str(r.get("label", "")).lower()
            score = float(r.get("score", 0))

            if "toxic" in label:
                toxic_score = max(toxic_score, score)

        flag = toxic_score >= threshold
        return flag, toxic_score

    except Exception as e:
        print("TEXT MODERATION ERROR:", e)
        return False, 0.0


# ---------- IMAGE MODERATION ----------
def moderate_image(image_path: str, threshold: float = 0.5):
    try:
        img = Image.open(image_path).convert("RGB")
        inputs = processor(text=labels, images=img, return_tensors="pt", padding=True)

        outputs = clip_model(**inputs)
        probs = outputs.logits_per_image.softmax(dim=1)[0]

        score = float(probs.max())
        idx = int(probs.argmax())
        label = labels[idx]

        harmful = (label != "non-harmful") and (score >= threshold)

        return harmful, label, score

    except Exception as e:
        print("IMAGE MODERATION ERROR:", e)
        return False, "unknown", 0.0