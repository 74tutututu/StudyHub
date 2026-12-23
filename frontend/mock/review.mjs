// Only the seeded network notes have corresponding example questions.
const samples = [
  [3, "哪个协议使用序列号和确认应答？", ["TCP", "HTTP", "UDP", "DNS"], 0],
  [
    3,
    "TCP 用什么机制确认数据已到达？",
    ["分层", "确认应答", "域名解析", "路由"],
    1,
  ],
  [2, "读取资源应使用哪种方法？", ["POST", "PATCH", "GET", "DELETE"], 2],
  [
    2,
    "笔记中用于提交数据的方法是什么？",
    ["GET", "POST", "HEAD", "OPTIONS"],
    1,
  ],
  [
    1,
    "哪一层位于网络层之上、应用层之下？",
    ["物理层", "表示层", "数据链路层", "传输层"],
    3,
  ],
];

export function demoReview() {
  const sessions = new Map();
  let nextId = 1;
  return async (request, course, user, route) => {
    const key = course.id + "/" + user.id;
    if (!sessions.has(key))
      sessions.set(key, {
        history: [],
        papers: new Map(),
        results: [],
        wrong: new Map(),
      });
    const { history, papers, results, wrong } = sessions.get(key);
    const post = request.method === "POST";
    const sources = await Promise.all(
      course.notes
        .filter((n) => n.id <= 3)
        .map(async (n) => ({
          title: n.title,
          note: n.id,
          text: (await n.file.text()).split("\n").pop(),
        })),
    );
    const json = Response.json;
    if (route === "chat") {
      if (!post) return json(history);
      const { query } = await request.json();
      const source = sources.find((s) =>
        query
          .toUpperCase()
          .includes(
            s.note === 1 ? "分层" : s.text.includes("TCP") ? "TCP" : "HTTP",
          ),
      );
      const turn = {
        question: query,
        answer: source ? source.text + " [1]" : "示例仅支持 TCP、HTTP 或分层。",
        sources: source ? [source] : [],
      };
      history.push(turn);
      return json(turn);
    }
    if (route === "stats" && !post) {
      return json({
        mode: "offline",
        results,
        wrong: [...wrong.values()],
        topics: [...new Set([...wrong.values()].map((q) => q.topic))],
        count: results.reduce((sum, r) => sum + r.questions.length, 0),
        correct: results.reduce((sum, r) => sum + r.score, 0),
      });
    }
    if (post && route === "advice") {
      const question = wrong.values().next().value;
      return json({
        advice: question
          ? "建议重读 " +
            question.source.title +
            "，回顾这道题：" +
            question.question
          : "暂无错题，尝试新的练习。",
      });
    }
    if (post && (route === "exams" || route === "retry")) {
      if (route === "exams" && sources.length !== 3)
        return json(
          {
            message:
              "模拟出题需要完整的计算机网络示例，请切换课程或重启模拟服务。",
          },
          { status: 422 },
        );
      const questions =
        route === "retry"
          ? [...wrong.values()]
          : samples.map(([note, question, options, correctAnswer]) => {
              const source = sources.find((s) => s.note === note);
              return {
                question,
                options,
                correctAnswer,
                topic: source.title,
                source,
                explanation: source.text,
              };
            });
      if (!questions.length)
        return json({ message: "暂无错题" }, { status: 422 });
      const id = nextId++;
      papers.set(id, questions);
      return json({
        id,
        questions: questions.map(({ question, options }) => ({
          question,
          options,
        })),
      });
    }
    if (post && /^exams\/\d+$/.test(route)) {
      const id = Number(route.split("/")[1]);
      const questions = papers.get(id);
      if (!questions)
        return json({ message: "试卷不存在或已提交" }, { status: 404 });
      const answers = await request.json();
      if (
        !Array.isArray(answers) ||
        answers.length !== questions.length ||
        answers.some((a) => ![0, 1, 2, 3].includes(a))
      )
        return json({ message: "请完成所有题目" }, { status: 400 });
      papers.delete(id);
      let score = 0;
      questions.forEach((q, i) => {
        if (answers[i] === q.correctAnswer) {
          score++;
          wrong.delete(q.question);
        } else wrong.set(q.question, q);
      });
      const result = {
        id,
        answers,
        questions,
        score,
        submitted: new Date().toISOString(),
      };
      results.unshift(result);
      return json(result);
    }
    return json({ message: "此接口尚未模拟" }, { status: 404 });
  };
}
