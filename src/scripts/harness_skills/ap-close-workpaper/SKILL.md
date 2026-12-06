---
name: ap-close-workpaper
description: Save a Thai month-end AP review workpaper to file memory so a reviewer can pick it up later. Use when the user asks to save, record or hand over the review.
---

# AP close workpaper

1. Write one Markdown file with `file_memory_write`, named `ap-review-<as-of date>.md`.
2. Sections in Thai: ขอบเขต, ผลตรวจก่อนจ่าย, กระทบยอดหลังจ่าย, รายการค้างและลำดับงาน, ข้อจำกัดของข้อมูล, ผู้รับผิดชอบถัดไป.
3. Every finding names its source: rules tool, SQL query or policy section.
4. Mark the file "ฉบับร่างสำหรับผู้ตรวจทาน ข้อมูลสมมติ". It is a note, not an AP record, approval or payment instruction.
5. Before writing, read any earlier workpaper with `file_memory_ls` / `file_memory_read` and note what changed.
