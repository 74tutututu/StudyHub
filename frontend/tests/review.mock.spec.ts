import { test, expect } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "林一 · 创建课程" }).click();
  await page.getByRole("button", { name: "计算机网络" }).click();
});

test("a failed request preserves the question and a bad citation is flagged", async ({
  page,
}) => {
  await page.getByRole("button", { name: "课程问答" }).click();
  const query = page.getByLabel("问题");
  await query.fill("TCP");
  await page.route(
    "**/review/*/chat",
    (route) =>
      route.fulfill({ status: 504, json: { message: "模型请求超时" } }),
    { times: 1 },
  );
  await page.getByRole("button", { name: "提问", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("模型请求超时");
  await expect(query).toHaveValue("TCP");
  await page.route(
    "**/review/*/chat",
    (route) =>
      route.fulfill({
        json: { question: "TCP", answer: "见 [8]", sources: [] },
      }),
    { times: 1 },
  );
  await page.getByRole("button", { name: "提问", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("引用编号与资料不符");
  await expect(page.locator(".citation")).toHaveCount(0);
});

test("an invalid exam response never renders the answer key", async ({
  page,
}) => {
  await page.route("**/review/*/exams", (route) =>
    route.fulfill({
      json: {
        id: 9,
        questions: Array(5).fill({
          question: "bad",
          options: ["A", "B", "C", "D"],
          correctAnswer: 1,
        }),
      },
    }),
  );
  await page.getByRole("button", { name: "模拟考试" }).click();
  await page.getByLabel("复习主题").fill("TCP");
  await page.getByRole("button", { name: "生成试卷" }).click();
  await expect(page.getByRole("alert")).toContainText("试卷格式有误");
  await expect(page.getByRole("radio")).toHaveCount(0);
});

test("a paper without an ID or with non-array options can be regenerated", async ({
  page,
}) => {
  await page.getByRole("button", { name: "模拟考试" }).click();
  await page.getByLabel("复习主题").fill("TCP");
  for (const paper of [
    {
      questions: Array(5).fill({
        question: "missing id",
        options: ["A", "B", "C", "D"],
      }),
    },
    {
      id: 8,
      questions: Array(5).fill({ question: "bad options", options: "ABCD" }),
    },
  ]) {
    await page.route(
      "**/review/*/exams",
      (route) => route.fulfill({ json: paper }),
      { times: 1 },
    );
    const generate = page.getByRole("button", { name: "生成试卷" });
    await generate.click();
    await expect(page.getByRole("alert")).toContainText("试卷格式有误", {
      timeout: 3000,
    });
    await expect(page.getByRole("radio")).toHaveCount(0);
    await expect(generate).toBeEnabled();
  }
});

test("a failed file is visible and an empty course has no practice material", async ({
  page,
}) => {
  await page.route("**/api/courses/2/notes", (route) =>
    route.fulfill({
      json: [
        { title: "scan.pdf", name: "林一", bytes: 33, id: 8, state: "FAILED" },
      ],
    }),
  );
  await page.getByRole("button", { name: "刷新列表" }).click();
  await expect(page.getByText("解析失败", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "数据库原理" }).click();
  await page.getByRole("button", { name: "学习统计" }).click();
  await expect(page.getByText("完成一次考试后即可查看统计。")).toBeVisible();
  await page.getByRole("button", { name: "模拟考试" }).click();
  await page.getByLabel("复习主题").fill("SQL");
  await page.getByRole("button", { name: "生成试卷" }).click();
  await expect(page.getByRole("alert")).toContainText("请切换课程");
});

test("preview lets a student practice and review missed questions", async ({
  page,
}) => {
  await page.getByRole("button", { name: "模拟考试" }).click();
  await page.getByLabel("复习主题").fill("TCP");
  await page.getByRole("button", { name: "生成试卷" }).click();
  const rows = page.locator("fieldset");
  await expect(rows).toHaveCount(5);
  for (const row of await rows.all())
    await row.getByRole("radio").first().check();
  await page.getByRole("button", { name: "交卷" }).click();
  await expect(page.getByText("答对 1 / 5 题")).toBeVisible();
  await page.getByRole("button", { name: "错题本" }).click();
  const advice = page.getByRole("button", { name: "复习建议" });
  await expect(advice).toBeVisible({ timeout: 3000 });
  await page.route(
    "**/review/*/advice",
    (route) =>
      route.fulfill({ status: 504, json: { message: "建议生成超时" } }),
    { times: 1 },
  );
  await advice.click();
  await expect(page.getByRole("alert")).toContainText("建议生成超时");
  await advice.click();
  await expect(page.getByText(/建议重读/)).toBeVisible();
  await page.getByRole("button", { name: "开始重练" }).click();
  await expect(rows).toHaveCount(4);
});
