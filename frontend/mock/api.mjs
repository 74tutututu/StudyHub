import { Readable } from "node:stream";
import { demoReview } from "./review.mjs";

const users = [
  { id: 1, name: "林一", token: "demo-owner" },
  { id: 2, name: "陈雨", token: "demo-student" },
];

function noteState(uploaded) {
  const elapsed = Date.now() - uploaded;
  return elapsed < 3000 ? "QUEUED" : elapsed < 6500 ? "PENDING" : "READY";
}

function seedNote(id, title, text) {
  const file = new File([text], title);
  return { id, title, file, author: 1, name: "林一", uploaded: 0 };
}

// Each Vite server owns a single classroom shared by its browser sessions.
export function createDemo() {
  const review = demoReview();
  const courses = [
    {
      id: 2,
      title: "计算机网络",
      code: "net-2026",
      owner: 1,
      members: [1],
      notes: [
        seedNote(
          3,
          "第 03 章 · 传输层与 TCP.md",
          "# TCP\nTCP 以序列号和确认应答实现可靠传输。",
        ),
        seedNote(
          2,
          "第 02 章 · HTTP 复习提纲.md",
          "# HTTP\nGET 请求用于读取资源，POST 请求提交数据。",
        ),
        seedNote(
          1,
          "第 01 章 · 网络分层.txt",
          "应用层、传输层、网络层、数据链路层、物理层。",
        ),
      ],
    },
    {
      id: 1,
      title: "数据库原理",
      code: "db-2026",
      owner: 1,
      members: [1],
      notes: [],
    },
  ];
  let nextNote = 4;
  return async (request) => {
    const { pathname, searchParams } = new URL(request.url);
    const post = request.method === "POST";
    const get = request.method === "GET";
    const json = Response.json;
    const fail = (status, message) => json({ message }, { status });
    if (post && pathname === "/api/auth/login") {
      const { name } = await request.json();
      const account = users.find((u) => u.name === name);
      return account ? json(account) : fail(401, "请选择演示账号");
    }
    const user = users.find(
      (u) => request.headers.get("authorization") === "Bearer " + u.token,
    );
    if (!user) return fail(401, "请重新选择演示账号");

    if (get && pathname === "/api/courses") {
      const start = Math.max(0, Number(searchParams.get("page")) || 0) * 50;
      return json(
        courses
          .filter((c) => !c.deleted && c.members.includes(user.id))
          .slice(start, start + 50)
          .map(({ id, title, owner, code }) => ({
            id,
            title,
            owner,
            code: owner === user.id ? code : null,
          })),
      );
    }
    if (post && pathname === "/api/courses") {
      const { title } = await request.json();
      if (!title?.trim() || title.length > 100)
        return fail(400, "请检查课程名称");
      const id = courses.length + 1;
      courses.unshift({
        id,
        title: title.trim(),
        code: "demo-" + id,
        owner: user.id,
        members: [user.id],
        notes: [],
      });
      return json({ id });
    }
    if (post && pathname === "/api/courses/join") {
      const { code } = await request.json();
      const course = courses.find((c) => !c.deleted && c.code === code);
      if (!course) return fail(404, "邀请码无效");
      if (!course.members.includes(user.id)) course.members.push(user.id);
      return json({ id: course.id });
    }
    const reviewRoute = pathname.match(/^\/review\/(\d+)\/(.+)$/);
    const route =
      reviewRoute ??
      pathname.match(/^\/api\/courses\/(\d+)(?:\/(owner))?$/) ??
      pathname.match(
        /^\/api\/courses\/(\d+)\/(access|members|notes)(?:\/(\d+)(?:\/(like|star))?)?$/,
      );
    if (!route) return fail(404, "此接口尚未模拟");
    const course = courses.find((c) => c.id === Number(route[1]));
    if (course?.deleted || !course?.members.includes(user.id))
      return fail(403, "无权访问该课程");
    if (reviewRoute) return review(request, course, user, reviewRoute[2]);
    const [, , resource, target, kind] = route;
    if (!resource || resource === "owner") {
      if (course.owner !== user.id) return fail(403, "仅课程所有者可操作");
      if (resource === "owner" && request.method === "PUT") {
        const { student } = await request.json();
        if (student === user.id || !course.members.includes(student))
          return fail(400, "请选择其他现有成员");
        course.owner = student;
        course.code = crypto.randomUUID().slice(0, 13);
      } else if (!resource && request.method === "PATCH") {
        const { title } = await request.json();
        if (!title?.trim() || title.length > 100)
          return fail(400, "请检查课程名称");
        course.title = title.trim();
      } else if (!resource && request.method === "DELETE") {
        course.deleted = true;
      } else return fail(405, "暂不支持该操作");
      return new Response();
    }
    if (kind && resource !== "notes") return fail(404, "无效的笔记操作");
    if (resource === "access")
      return get ? json({ user: user.id }) : fail(405, "仅支持查询");
    if (resource === "members") {
      if (get && !target)
        return json(
          course.members
            .map((id) => ({
              id,
              name: users.find((u) => u.id === id).name,
              uploads: course.notes.filter(
                (n) => n.author === id && noteState(n.uploaded) === "READY",
              ).length,
            }))
            .sort((a, b) => b.uploads - a.uploads || a.id - b.id),
        );
      if (request.method !== "DELETE" || !target)
        return fail(405, "暂不支持该操作");
      const id = Number(target);
      if (id === course.owner || (user.id !== course.owner && user.id !== id))
        return fail(403, "不可移除");
      course.members = course.members.filter((m) => m !== id);
      return new Response();
    }
    if (target) {
      const note = course.notes.find((n) => n.id === Number(target));
      if (!note) return fail(404, "找不到文件");
      if (post && kind) {
        const on = searchParams.get("on");
        if (on !== "true" && on !== "false") return fail(400, "请选择操作");
        const ids = (note[kind] ??= new Set());
        if (on === "true") ids.add(user.id);
        else ids.delete(user.id);
        return new Response();
      }
      if (kind) return fail(405, "请使用 POST");
      if (request.method === "DELETE") {
        if (user.id !== note.author && user.id !== course.owner)
          return fail(403, "无权删除");
        course.notes = course.notes.filter((n) => n !== note);
        return new Response();
      }
      if (!get) return fail(405, "暂不支持该操作");
      return new Response(note.file, {
        headers: { "Content-Type": "application/octet-stream" },
      });
    }
    if (get) {
      return json(
        course.notes.map(({ file, uploaded, like, star, ...note }) => {
          return {
            ...note,
            state: noteState(uploaded),
            bytes: file.size,
            likes: like?.size ?? 0,
            liked: like?.has(user.id) ?? false,
            starred: star?.has(user.id) ?? false,
          };
        }),
      );
    }
    if (post && !target) {
      const file = (await request.formData()).get("file");
      if (
        !(file instanceof File) ||
        !file.size ||
        !/\.(pdf|md|txt)$/i.test(file.name)
      )
        return fail(400, "请选择非空 PDF、MD 或 TXT 文件");
      if (file.size > 10 * 1024 * 1024)
        return fail(413, "文件大小不能超过 10 MB");
      if (course.notes.some((n) => n.title === file.name))
        return fail(409, "该课程已有同名文件");
      const id = nextNote++;
      course.notes.unshift({
        id,
        title: file.name,
        file,
        author: user.id,
        name: user.name,
        uploaded: Date.now(),
      });
      return json({ id });
    }
    return fail(405, "暂不支持该操作");
  };
}

export function mockApi() {
  return {
    name: "studyhub-demo",
    configureServer(server) {
      const respond = createDemo();
      server.middlewares.use(async (req, res, next) => {
        if (!/^\/(api|review)\//.test(req.url)) return next();
        try {
          const request = new Request(new URL(req.url, "http://localhost"), {
            method: req.method,
            headers: req.headers,
            body: ["POST", "PUT", "PATCH"].includes(req.method)
              ? Readable.toWeb(req)
              : undefined,
            duplex: "half",
          });
          const result = await respond(request);
          res.writeHead(result.status, Object.fromEntries(result.headers));
          res.end(Buffer.from(await result.arrayBuffer()));
        } catch {
          res.writeHead(400, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ message: "请检查模拟请求格式" }));
        }
      });
    },
  };
}
