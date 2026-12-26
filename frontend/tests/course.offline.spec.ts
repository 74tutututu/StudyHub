import { test, expect, type Browser, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";

const capture = process.env.STUDYHUB_CAPTURE === "1";
const site = process.env.STUDYHUB_E2E === "site";
const live = site && process.env.STUDYHUB_EXPECT_MODE === "live";
const pause = (page: Page, ms = 1200) =>
  capture ? page.waitForTimeout(ms) : Promise.resolve();
async function frame(page: Page, name: string) {
  if (!capture) return;
  await page.evaluate(() => window.scrollTo(0, 0));
  await pause(page, 400);
  await page.screenshot({
    path: "test-results/demo/" + name + ".png",
    mask: [page.locator(".invite strong")],
  });
  await pause(page, 1800);
}

async function register(browser: Browser, role: string) {
  const size = { width: 1360, height: 900 };
  const page = await browser.newPage({
    viewport: size,
    recordVideo:
      capture && role === "Chen"
        ? { dir: "test-results/recording", size }
        : undefined,
  });
  await page.goto("/");
  if (role === "Lin") await frame(page, "login");
  await page.getByRole("button", { name: "立即注册" }).click();
  const name = role + "_" + randomUUID().slice(0, 7);
  const password = randomUUID();
  await page.getByLabel("用户名").fill(name);
  await page.getByLabel("密码").fill(password);
  await page.getByRole("button", { name: "注册并进入" }).click();
  await expect(page.getByText("从一门课开始")).toBeVisible();
  if (role === "Lin") {
    await button(page, "退出登录").click();
    await page.getByLabel("用户名").fill(name);
    await page.getByLabel("密码").fill("wrong-password");
    await button(page, "登录").click();
    await expect(page.getByText("账号或密码不正确")).toBeVisible();
    await page.getByLabel("密码").fill(password);
    await button(page, "登录").click();
    await expect(page.getByText("从一门课开始")).toBeVisible();
  }
  return page;
}

function button(page: Page, name: string) {
  return page.getByRole("button", { name, exact: true });
}

test("two students share a PDF and a non-member is refused", async ({
  browser,
  request,
}) => {
  if (site) {
    for (const service of ["learning", "review"]) {
      const health = await request.get("/health/" + service, {
        maxRedirects: 0,
      });
      expect(health.status()).toBe(200);
      expect((await health.json()).status).toBe("UP");
    }
  }
  const owner = await register(browser, "Lin");
  const outsider = await register(browser, "Guest");
  await button(owner, "创建课程").click();
  await owner.getByLabel("课程名称").fill("计算机网络");
  const created = owner.waitForResponse(
    (r) => r.url().endsWith("/api/courses") && r.request().method() === "POST",
  );
  await button(owner, "确认创建").click();
  const { id } = await (await created).json();
  if (site) {
    const stats = owner.waitForResponse((r) =>
      r.url().endsWith("/review/" + id + "/stats"),
    );
    await button(owner, "学习统计").click();
    expect((await (await stats).json()).mode).toBe(
      process.env.STUDYHUB_EXPECT_MODE,
    );
    await button(owner, "共享笔记").click();
  }
  const code = await owner.locator(".invite strong").innerText();
  const path = "/api/courses/" + id + "/notes";
  const upload = owner.waitForResponse(
    (r) => r.url().endsWith(path) && r.request().method() === "POST",
  );
  const file = "tests/fixtures/network-notes.pdf";
  await owner.locator("input[type=file]").setInputFiles(file);
  const saved = await upload;
  expect(saved.ok()).toBeTruthy();
  const { id: note } = await saved.json();
  await expect(owner.getByText("可检索", { exact: true })).toBeVisible({
    timeout: live ? 620000 : 30000,
  });
  await frame(owner, "upload");
  await owner.locator("input[type=file]").setInputFiles(file);
  await expect(owner.getByText("该课程已有同名文件")).toBeVisible();

  // Keep the third user's bearer token inside its own browser context.
  for (const url of [
    path,
    path + "/" + note,
    "/review/" + id + "/chat",
    "/review/" + id + "/stats",
    "/review/" + id + "/exams",
  ]) {
    const status = await outsider.evaluate(async (url) => {
      const { token } = JSON.parse(sessionStorage.getItem("user")!);
      return (
        await fetch(url, {
          headers: {
            Authorization: "Bearer " + token,
            "Content-Type": "application/json",
          },
          ...(url.endsWith("/exams")
            ? { method: "POST", body: JSON.stringify({ query: "TCP" }) }
            : {}),
        })
      ).status;
    }, url);
    expect(status).toBe(403);
  }
  const student = await register(browser, "Chen");
  await pause(student);
  await button(student, "加入课程").click();
  await frame(student, "join");
  await student.getByLabel("邀请码").fill("invalid");
  await button(student, "确认加入").click();
  await expect(student.getByText("邀请码无效")).toBeVisible();
  if (capture) {
    await student
      .getByLabel("邀请码")
      .evaluate((input) => input.setAttribute("type", "password"));
  }
  await student.getByLabel("邀请码").fill(code);
  await expect(student.getByText("邀请码无效")).toHaveCount(0);
  await pause(student);
  await button(student, "确认加入").click();
  await expect(
    student.getByText("network-notes.pdf", { exact: true }),
  ).toBeVisible();
  await expect(student.locator(".invite")).toHaveCount(0);
  await frame(student, "shared");
  if (capture) {
    await button(student, "课程成员").click();
    await expect(student.getByText("1 份可检索笔记")).toBeVisible();
    await frame(student, "members");
    await button(student, "关闭成员列表").click();
  }
  const download = student.waitForEvent("download");
  await button(student, "下载 network-notes.pdf").click();
  expect(await readFile(await (await download).path())).toEqual(
    await readFile(file),
  );
  await button(student, "课程问答").click();
  await student
    .getByLabel("问题")
    .fill(live ? "How does TCP support reliable delivery?" : "TCP");
  await pause(student);
  await button(student, "提问").click();
  const source = student
    .locator(".citation")
    .filter({ hasText: "acknowledgements" })
    .first();
  await expect(source.locator("summary")).toContainText("network-notes.pdf");
  await source.locator("summary").click();
  await expect(source.locator("blockquote")).toContainText("acknowledgements");
  if (live)
    await expect(student.locator(".answer").first()).toContainText(
      "acknowledgements",
    );
  await frame(student, "citation");
  if (!live) {
    await student.getByLabel("问题").fill("xyznoresult");
    await button(student, "提问").click();
    await expect(student.getByText("本次回答没有可核对的引用。")).toBeVisible();
  }
  await pause(student);
  await button(owner, "课程问答").click();
  await expect(owner.getByText("还没有提问记录")).toBeVisible();
  await button(student, "模拟考试").click();
  await student
    .getByLabel("复习主题")
    .fill(live ? "TCP UDP DNS HTTP Routers" : "TCP");
  await pause(student);
  const generated = student.waitForResponse((r) => r.url().endsWith("/exams"));
  await button(student, "生成试卷").click();
  const generatedResponse = await generated;
  expect(generatedResponse.status()).toBe(200);
  const paper = await generatedResponse.json();
  expect(paper.questions).toHaveLength(5);
  for (const q of paper.questions) {
    expect(Object.keys(q).sort()).toEqual(["options", "question"]);
    expect(q.options).toHaveLength(4);
  }
  const groups = student.locator("fieldset");
  await expect(groups).toHaveCount(5);
  await expect(button(student, "交卷")).toBeDisabled();
  await frame(student, "quiz");
  // Use only the visible handout to choose answers. The offline service shuffles the options.
  const handout = [
    "TCP uses acknowledgements to support reliable delivery.",
    "UDP sends datagrams without a delivery guarantee.",
    "DNS maps domain names to IP addresses.",
    "HTTP defines requests and responses for web resources.",
    "Routers forward packets between networks.",
  ]
    .join(" ")
    .replace(/\s+/g, " ");
  const choices: number[] = [];
  for (const [i, q] of paper.questions.entries()) {
    const line = q.question.split(" · ")[1].replace(/\s+/g, " ");
    const answer = q.options.findIndex((option: string) =>
      handout.includes(line.replaceAll("____", option)),
    );
    expect(answer).toBeGreaterThanOrEqual(0);
    choices.push(i === 0 ? (answer + 1) % 4 : answer);
    await groups.nth(i).getByRole("radio").nth(choices[i]).check();
    await pause(student, 700);
  }
  if (!capture) {
    await button(student, "共享笔记").click();
    await button(student, "模拟考试").click();
  }
  const graded = student.waitForResponse((r) =>
    r.url().endsWith("/exams/" + paper.id),
  );
  await button(student, "交卷").click();
  const result = await (await graded).json();
  expect(result.answers).toEqual(choices);
  expect(result.score).toBe(4);
  await expect(
    student.getByText("答对 " + result.score + " / 5 题"),
  ).toBeVisible();
  await frame(student, "grade");
  await button(student, "错题本").click();
  await frame(student, "retry");
  await expect(button(student, "复习建议")).toBeVisible({ timeout: 3000 });
  await button(student, "复习建议").click();
  if (live)
    await expect(student.locator(".advice")).toContainText(/复习建议\s*\S+/);
  else
    await expect(student.getByText(/建议重读 network-notes.pdf/)).toBeVisible();
  await frame(student, "advice");
  await button(student, "开始重练").click();
  await expect(groups).toHaveCount(1);
  await groups
    .getByRole("radio")
    .nth(result.questions[0].correctAnswer)
    .check();
  await pause(student);
  await button(student, "交卷").click();
  await expect(student.getByText("答对 1 / 1 题")).toBeVisible();
  await pause(student);
  await button(student, "错题本").click();
  await expect(student.getByText("暂无待练错题")).toBeVisible();
  await pause(student);
  await button(student, "学习统计").click();
  await expect(student.getByText("5 / 6", { exact: true })).toBeVisible();
  await expect(student.getByText("83%")).toBeVisible();
  await frame(student, "stats");
  if (capture) {
    const recording = student.video()!;
    await student.close();
    await recording.saveAs("test-results/demo/student.webm");
  }
});
