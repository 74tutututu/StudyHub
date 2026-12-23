import { test, expect } from "@playwright/test";
import { button, classroom } from "./classroom";

test("a lost submit response recovers this paper from real grade history", async ({
  request,
  page,
}) => {
  const { member, id } = await classroom(request);
  await member.login(page);
  await button(page, "模拟考试").click();
  await page.getByLabel("复习主题").fill("TCP");
  await button(page, "生成试卷").click();
  const rows = page.locator("fieldset");
  await expect(rows).toHaveCount(5);
  for (const row of await rows.all())
    await row.getByRole("radio").first().check();
  await page.route(
    "**/review/*/exams/*",
    async (route) => {
      const grade = await route.fetch();
      expect(grade.status()).toBe(200);
      await route.abort("connectionreset");
    },
    { times: 1 },
  );
  await button(page, "交卷").click();
  await expect(button(page, "新建考试")).toBeVisible({ timeout: 4000 });
  const stats = await request.get("/review/" + id + "/stats", {
    headers: member.headers,
  });
  const { results } = await stats.json();
  expect(results).toHaveLength(1);
  await expect(
    page.getByText("答对 " + results[0].score + " / 5 题"),
  ).toBeVisible();
});

test("statistics opened during a submission refresh after grading", async ({
  request,
  page,
}) => {
  const { member } = await classroom(request);
  await member.login(page);
  await button(page, "模拟考试").click();
  await page.getByLabel("复习主题").fill("TCP");
  await button(page, "生成试卷").click();
  const rows = page.locator("fieldset");
  await expect(rows).toHaveCount(5);
  for (const row of await rows.all())
    await row.getByRole("radio").first().check();
  let release!: () => void;
  const ready = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/review/*/exams/*", async (route) => {
    await ready;
    await route.continue();
  });
  await button(page, "交卷").click();
  await button(page, "学习统计").click();
  try {
    await expect(page.getByText("完成一次考试后即可查看统计。")).toBeVisible();
  } finally {
    release();
  }
  await expect(page.getByText("交卷记录")).toBeVisible({ timeout: 4000 });
});
