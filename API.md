

这是豆包1.8的公测

curl https://ark.cn-beijing.volces.com/api/v3/responses \
-H "Authorization: Bearer cc2edbb6-ceec-4702-aaf1-011ca035f3f4" \
-H 'Content-Type: application/json' \
-d '{
    "model": "doubao-seed-1-8-251228",
    "input": [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_image",
                    "image_url": "https://ark-project.tos-cn-beijing.volces.com/doc_image/ark_demo_img_1.png"
                },
                {
                    "type": "input_text",
                    "text": "你看见了什么？"
                }
            ]
        }
    ]
}'



这是百度paddleOCR的API

curl https://qianfan.baidubce.com/v2/ocr/paddleocr \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer bce-v3/ALTAK-Tuwiorke04jRMSI7EPqoj/c35f3529ee16d254824b51cba89d955330d73167" \
  -d '{
    "model":"paddleocr-vl-0.9b",
    "file": "https://****.com/image1.jpg",
    "fileType": 1,
    "useChartRecognition": true,
    "useDocUnwarping":true,
    "useLayoutDetection":true,
    "layoutNms":true,
    "repetitionPenalty":1.0,
    "temperature":0,
    "topP":1.0,
    "minPixels":147384,
    "maxPixels":2822400,
    "visualize":true
}'





