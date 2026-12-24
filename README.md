# chatbot-service

Trợ lý học IELTS của IELTSPath, viết bằng Python. Học viên hỏi nghĩa của từ hoặc lý thuyết IELTS bằng tiếng Việt, chatbot trả lời theo bài học của IELTSPath và ghi rõ nguồn.

Hiện tại: **version 1**, chạy trên terminal, chưa nối vào web IELTSPath.

## Lộ trình

| Version | Chatbot làm được gì | Trạng thái |
| --- | --- | --- |
| 0. Tra từ | Tra nghĩa từ vựng | Xong, gộp vào version 1 |
| 1. RAG cơ bản | Trả lời câu hỏi lý thuyết theo bài học | Xong |
| 2. Tìm kiếm thông minh hơn | Hiểu câu hỏi dùng từ khác với bài học | Tiếp theo |
| 3. Agent | Tự chọn cách xử lý, tự kiểm tra câu trả lời | Chưa làm |
| 4. Gắn vào IELTSPath | Học viên chat ngay trên web | Chưa làm |
| 5. Fine-tuning | Thử huấn luyện thêm model tìm kiếm | Chưa làm |

Mỗi version phải chạy được và được đo bằng cùng một bộ câu hỏi mẫu trước khi sang version sau.

### Version 0 và 1: tra từ và RAG cơ bản

- Tra nghĩa, từ loại và ví dụ trong 8.541 mục từ vựng.
- Trả lời câu hỏi lý thuyết từ 116 bài học, kèm tên bài đã dùng.
- Không tìm thấy trong bài học thì nói không biết.
- Chấm bằng 21 câu hỏi mẫu.

Kỹ thuật: cắt bài thành đoạn, tìm theo từ khóa (BM25 tự viết), gọi model chạy trên máy qua Ollama.

Kết quả đo phần tìm kiếm và tra từ: **19/21 câu**. Hai câu trượt là điểm yếu của tìm theo từ khóa, cũng là lý do có version 2:

- "Làm sao để bài viết của tôi đỡ rời rạc?": bài học dùng từ "mạch lạc" nên không khớp.
- "Speaking Part 3 khác Part 1 chỗ nào?": tìm ra các bài về Part 1 nhưng thiếu bài về Part 3.

### Version 2: tìm kiếm thông minh hơn

- Tìm theo nghĩa của câu hỏi (embedding).
- Kết hợp tìm theo từ khóa và tìm theo nghĩa, rồi xếp hạng lại kết quả.
- Lưu dữ liệu tìm kiếm trong PostgreSQL với pgvector.
- Giao diện web đơn giản để dùng thử (Gradio).

Xong khi: đúng nhiều hơn 19 câu trên cùng bộ 21 câu hỏi.

### Version 3: agent

- Model tự chọn tra từ hay tìm bài học. Version 1 chọn bằng luật viết sẵn.
- Tự kiểm tra câu trả lời, chưa ổn thì viết lại câu hỏi và tìm lại, tối đa 2 lần.
- Nhớ các câu hỏi trước trong cuộc trò chuyện.
- Xem lại được từng bước chatbot đã làm.

Kỹ thuật: LangGraph, tool calling, Langfuse.

Xong khi: chọn đúng cách xử lý cho hầu hết câu hỏi mẫu, không câu nào thử lại quá 2 lần.

### Version 4: gắn vào IELTSPath

- Học viên chat ngay trên web IELTSPath, đi qua API gateway.
- Giới hạn số lượt hỏi mỗi ngày.
- Không trả lời khi học viên đang làm bài thi; không lộ đáp án hay bài học chưa mở.

Kỹ thuật: FastAPI, Docker, Redis.

Xong khi: chạy được bằng Docker cùng các service khác và giữ đúng các giới hạn trên.

### Version 5: fine-tuning

- Huấn luyện thêm model embedding trên dữ liệu IELTS (LoRA).
- So với version trước trên cùng bộ câu hỏi, không tốt hơn thì không dùng.

## Chatbot không làm

- Không chấm band Writing hay Speaking. Việc đó của [`grading-service`](https://github.com/hieult-dev/grading-service).
- Không đưa đáp án bài thi.
- Không trả lời bằng kiến thức ngoài bài học.

## Chạy thử

Cần có [uv](https://docs.astral.sh/uv/) và Docker. Chạy các lệnh sau trong thư mục này.

Lần đầu, bật Ollama và tải model (khoảng 3,4 GB):

```bash
docker compose up -d
docker compose exec ollama ollama pull gemma3:4b
```

File `docker-compose.yml` mặc định dùng card NVIDIA. Máy không có thì xóa dòng `gpus: all`, model sẽ chạy bằng CPU và chậm hơn.

```bash
uv run main.py                      # hỏi đáp liên tục, gõ "thoat" để dừng
uv run main.py "skimming là gì"     # hỏi một câu
```

Tra từ không cần model, chỉ câu hỏi về bài học mới cần. Muốn dùng model của dịch vụ khác có API kiểu OpenAI, làm theo hướng dẫn trong `.env.example`.

## Kiểm tra

```bash
uv run pytest                 # test code, không gọi model
uv run run_evals.py           # chấm phần tìm kiếm và tra từ, không gọi model
uv run run_evals.py --llm     # chấm cả câu trả lời của model
```

## Dữ liệu

`data/lessons.json` và `data/vocabulary.json` lấy từ `content-service` và `library-service`. Chỉ có lý thuyết của bài đã xuất bản và từ đang dùng, không có câu hỏi hay đáp án.

Nhiều bài học do AI soạn và chưa được chuyên gia IELTS duyệt, nên câu trả lời đúng theo bài học vẫn có thể sai kiến thức.

Khi repo này nằm trong [backend](https://github.com/hieult-dev/backend), xuất lại dữ liệu bằng:

```bash
bash tools/export_data.sh ../..
```
