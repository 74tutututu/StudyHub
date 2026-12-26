import { expect, test } from "@playwright/test";
import { button, classroom } from "./classroom";

test("note reactions persist per user and only owner or author can delete", async ({
  page,
  request,
}) => {
  const { owner, member, path } = await classroom(request);
  await page.setViewportSize({ width: 360, height: 780 });
  await member.login(page);
  const like = button(page, "点赞 transport.txt");
  const star = button(page, "收藏 transport.txt");
  await expect(like).toBeVisible({ timeout: 3000 });
  await expect(button(page, "删除 transport.txt")).toHaveCount(0);
  await like.click();
  await expect(like).toHaveAttribute("aria-pressed", "true");
  await star.click();
  await expect(star).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await expect(like).toHaveAttribute("aria-pressed", "true");
  await expect(star).toHaveAttribute("aria-pressed", "true");
  const [note] = await (
    await request.get(path + "/notes", { headers: owner.headers })
  ).json();
  expect(note).toMatchObject({ likes: 1, liked: false, starred: false });
  await like.click();
  await expect(like).toHaveAttribute("aria-pressed", "false");
  await star.click();
  await expect(star).toHaveAttribute("aria-pressed", "false");
  await page
    .locator("input[type=file]")
    .setInputFiles({
      name: "mine.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("TCP and UDP are transport protocols."),
    });
  const remove = button(page, "删除 mine.txt");
  await expect(
    page.locator("article").filter({ hasText: "mine.txt" }),
  ).toContainText("可检索");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  page.once("dialog", (d) => d.dismiss());
  await remove.click();
  await expect(remove).toBeEnabled();
  page.once("dialog", (d) => d.accept());
  await remove.click();
  await expect(page.getByText("mine.txt")).toHaveCount(0);
  await expect(like).toBeVisible();
});
