import { ref } from "vue";
import { ElMessage } from "element-plus";
export const mockMode = import.meta.env.DEV && import.meta.env.MODE === "mock";
export const sessionKey = mockMode ? "studyhub-demo" : "user";
export type Course = {
  id: number;
  title: string;
  owner: number;
  code?: string | null;
};
export const courses = ref<Course[]>([]);
export function forgetCourse(id: number) {
  courses.value = courses.value.filter((course) => course.id !== id);
}
export async function* coursePages() {
  for (let page = 0; ; page++) {
    const batch: Course[] = await api("/api/courses?page=" + page);
    yield batch;
    if (batch.length < 50) return;
  }
}

async function refreshCourseRole(id: number) {
  const current = courses.value.find((course) => course.id === id);
  if (!current) return;
  // /access confirms membership only. Keep the workspace and its exam mounted.
  await api("/api/courses/" + id + "/access");
  for await (const batch of coursePages()) {
    const latest = batch.find((course) => course.id === id);
    if (!latest) continue;
    if (!courses.value.includes(current)) return;
    const lostOwnership =
      current.owner === user.value?.id && latest.owner !== current.owner;
    current.owner = latest.owner;
    current.code = latest.owner === user.value?.id ? latest.code : null;
    if (lostOwnership) ElMessage.warning("课程所有者已变更，你仍是课程成员");
    return;
  }
}

export type Note = {
  id: number;
  title: string;
  author: number;
  state: string;
  name: string;
  bytes: number;
  likes: number;
  liked: boolean;
  starred: boolean;
};
export type Source = { note: number; title: string; text: string };
export type Turn = { question: string; answer: string; sources: Source[] };
export type Question = {
  question: string;
  options: string[];
  correctAnswer: number;
  explanation: string;
  topic: string;
  source: Source;
};
export type Result = {
  id: number;
  submitted: string;
  score: number;
  answers: number[];
  questions: Question[];
};
export type Stats = {
  results: Result[];
  topics: string[];
  wrong: Question[];
  count: number;
  correct: number;
  mode: string;
};
type Session = { name: string; id: number; token: string };
function readSession(): Session | null {
  const raw = sessionStorage.getItem(sessionKey);
  if (raw === null) return null;
  try {
    const value = JSON.parse(raw);
    if (
      Number.isSafeInteger(value?.id) &&
      typeof value.name === "string" &&
      typeof value.token === "string" &&
      value.token.trim()
    )
      return value;
  } catch {
    // A truncated record must not prevent the login form from mounting.
  }
  sessionStorage.removeItem(sessionKey);
  return null;
}
export const user = ref(readSession());
export function logout() {
  sessionStorage.removeItem(sessionKey);
  location.reload();
}
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}
export async function api(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
) {
  const headers = new Headers();
  if (user.value) headers.set("Authorization", "Bearer " + user.value.token);
  const form = body instanceof FormData;
  if (!form) headers.set("Content-Type", "application/json");
  const r = await fetch(path, {
    method,
    headers,
    body: form ? body : JSON.stringify(body),
    signal: AbortSignal.timeout(95000),
  });
  if (!r.ok) {
    if (r.status === 401 && user.value) logout();
    const course = path.match(/^\/(?:api\/courses|review)\/(\d+)(?:\/|$)/)?.[1];
    if (r.status === 403 && course) {
      // A rejected management action does not necessarily revoke membership.
      if (["DELETE", "PATCH", "PUT"].includes(method)) {
        await refreshCourseRole(Number(course));
      } else if (courses.value.some((c) => c.id === Number(course))) {
        forgetCourse(Number(course));
        ElMessage.warning("你已不在该课程中");
      }
    }
    const message = (await r.json().catch(() => ({}))).message;
    if (path === "/api/courses/join" && r.status === 404)
      throw Error("邀请码无效");
    if (path === "/api/auth/register" && r.status === 409)
      throw Error("用户名已存在");
    if (path.endsWith("/notes") && r.status === 409)
      throw Error("该课程已有同名文件");
    if (path.endsWith("/owner") && r.status === 400)
      throw Error("该成员已不可选，请重新打开课程管理");
    if (method === "DELETE" && r.status === 409 && path.includes("/notes/"))
      throw Error("笔记暂时无法删除，请稍后重试");
    throw new ApiError(
      r.status,
      message ||
        (
          {
            401: "账号或密码不正确",
            403: "无权访问课程",
            404: "找不到课程或文件",
            409: "用户名或文件名重复",
            413: "文件太大",
            400: "请检查输入格式",
          } as Record<number, string>
        )[r.status] ||
        "操作失败，请稍后再试",
    );
  }
  if (r.headers.get("content-type")?.includes("octet-stream")) return r.blob();
  return r.status !== 204 && r.headers.get("content-type")?.includes("json")
    ? r.json()
    : null;
}
export function messageOf(e: unknown) {
  if (e instanceof DOMException && e.name === "TimeoutError")
    return "请求超时，请检查服务状态后重试";
  if (e instanceof TypeError) return "服务连接失败，请稍后再试";
  return e instanceof Error ? e.message : "网络请求失败";
}
export function error(e: unknown) {
  ElMessage.error(messageOf(e));
}
export async function download(course: number, note: number, title: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    await api("/api/courses/" + course + "/notes/" + note),
  );
  link.download = title;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 3000);
}
