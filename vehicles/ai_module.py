from ultralytics import YOLO
import requests
from django.conf import settings

model = YOLO("yolov8n.pt")


def ask_llm(detections):
    try:
        prompt = f"""
Ты система диагностики транспортных средств.

Вот что обнаружено на изображении:
{detections}

Сделай краткое заключение:
- есть ли транспорт
- есть ли повреждения (если нет — скажи)
- что это за объект

Ответ на русском, 2-3 предложения.
"""

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-4o-mini",
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
        )

        data = response.json()
        return data['choices'][0]['message']['content']

    except Exception as e:
        return f"Ошибка LLM: {str(e)}"


def analyze_image(image_path):
    try:
        results = model(image_path)
        result = results[0]

        if len(result.boxes) == 0:
            detections_text = "ничего не обнаружено"
            avg_conf = 0
        else:
            detections = []
            confidences = []

            for box in result.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                label = model.names[cls_id]

                detections.append(f"{label} ({conf:.2f})")
                confidences.append(conf)

            detections_text = ", ".join(detections)
            avg_conf = sum(confidences) / len(confidences)

        ai_text = ask_llm(detections_text)

        return {
            "text": ai_text,
            "confidence": round(avg_conf * 100, 1)
        }

    except Exception as e:
        return {
            "text": f"Ошибка AI: {str(e)}",
            "confidence": 0
        }