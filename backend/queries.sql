-- 1. How many rows are in each table? (expect 3000 / 500 / 45000)
SELECT 'questions' AS tbl, COUNT(*) FROM questions
UNION ALL SELECT 'papers', COUNT(*) FROM papers
UNION ALL SELECT 'paper_items', COUNT(*) FROM paper_items;

-- 2. See one centre's full paper with options and answer
SELECT pos, question_text, option_a, option_b, option_c, option_d, answer_key
FROM paper_items WHERE paper_id = 'P001' ORDER BY pos;

-- 3. All hard questions (difficulty 5) in one topic
SELECT qid, setter, question_text, answer
FROM questions WHERE topic = 'Physics' AND difficulty = 5;

-- 4. How many questions each setter wrote (expect 75 each)
SELECT setter, COUNT(*) AS total FROM questions GROUP BY setter ORDER BY setter;

-- 5. RULE CHECKS: each of these should return 0
-- 5a. every paper has exactly 9 questions per topic
SELECT COUNT(*) AS bad_topic FROM (
  SELECT pi.paper_id, q.topic FROM paper_items pi JOIN questions q ON q.qid = pi.qid
  GROUP BY pi.paper_id, q.topic HAVING COUNT(*) <> 9) t;
-- 5b. no paper has more than 6 questions from one setter
SELECT COUNT(*) AS bad_setter FROM (
  SELECT pi.paper_id, q.setter FROM paper_items pi JOIN questions q ON q.qid = pi.qid
  GROUP BY pi.paper_id, q.setter HAVING COUNT(*) > 6) t;

-- 6. Difficulty mix of one paper
SELECT q.difficulty, COUNT(*) AS questions
FROM paper_items pi JOIN questions q ON q.qid = pi.qid
WHERE pi.paper_id = 'P001' GROUP BY q.difficulty ORDER BY q.difficulty;

-- 7. Same question at two centres: different numbers and answer letters
SELECT paper_id, pos, question_text, answer_key
FROM paper_items WHERE qid = (SELECT qid FROM paper_items WHERE paper_id = 'P001' AND pos = 1)
ORDER BY paper_id LIMIT 5;

-- 8. How many questions two papers share
SELECT COUNT(*) AS shared FROM paper_items a JOIN paper_items b ON a.qid = b.qid
WHERE a.paper_id = 'P001' AND b.paper_id = 'P002';
