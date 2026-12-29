<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";
import {
  Upload,
  Download,
  RefreshCw,
  Files,
  ThumbsUp,
  Star,
  Trash2,
} from "lucide-vue-next";
import { api, error, download, user, type Course, type Note } from "../api";
const props = defineProps<{ course: Course }>();
const path = "/api/courses/" + props.course.id + "/notes";
const notes = ref<Note[]>([]);
const busy = ref(false);
const changing = ref(new Set<number>());
const loading = ref(true);
const failed = ref(false);
const picker = ref<HTMLInputElement>();
const labels: Record<string, string> = {
  QUEUED: "排队中",
  PENDING: "解析中",
  READY: "可检索",
  FAILED: "解析失败",
};
let timer: number | undefined;
let generation = 0;
let closed = false;
async function refresh() {
  if (closed) return;
  const current = ++generation;
  window.clearTimeout(timer);
  loading.value = true;
  try {
    const rows: Note[] = await api(path);
    if (current !== generation) return;
    notes.value = rows;
    failed.value = false;
    if (rows.some((n) => ["PENDING", "QUEUED"].includes(n.state)))
      timer = window.setTimeout(refresh, 4000);
  } catch (e) {
    if (current !== generation) return;
    failed.value = true;
    notes.value = [];
    error(e);
  } finally {
    if (current === generation) loading.value = false;
  }
}
onMounted(refresh);
onUnmounted(() => {
  closed = true;
  generation++;
  window.clearTimeout(timer);
});
async function upload() {
  const input = picker.value;
  const file = input?.files?.[0];
  if (!file || !input || busy.value) return;
  busy.value = true;
  try {
    if (!file.size || !/\.(pdf|md|txt)$/i.test(file.name))
      throw Error("请选择非空 PDF、MD 或 TXT 文件");
    if (file.size > 10 * 1024 * 1024) throw Error("文件大小不能超过 10 MB");
    const data = new FormData();
    data.append("file", file);
    await api(path, data);
    await refresh();
  } catch (e) {
    if (!closed) error(e);
  } finally {
    busy.value = false;
    input.value = "";
  }
}
async function change(note: Note, action: "like" | "star" | "delete") {
  if (changing.value.has(note.id)) return;
  if (
    action === "delete" &&
    !window.confirm(
      "确认删除「" + note.title + "」？所有成员都将无法再下载此文件。",
    )
  )
    return;
  changing.value.add(note.id);
  const url = path + "/" + note.id;
  try {
    if (action === "delete") await api(url, undefined, "DELETE");
    else {
      const on = action === "like" ? !note.liked : !note.starred;
      await api(url + "/" + action + "?on=" + on, undefined, "POST");
    }
    await refresh();
  } catch (e) {
    if (!closed) error(e);
  } finally {
    changing.value.delete(note.id);
  }
}
function size(bytes: number) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 ** 2) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / 1024 ** 2).toFixed(1) + " MB";
}
</script>
<template>
  <div class="pane">
    <div class="row">
      <h3>
        课程资料 <span class="count">{{ notes.length }}</span>
      </h3>
      <button
        class="quiet"
        aria-label="刷新列表"
        title="刷新列表"
        :disabled="loading"
        @click="refresh"
      >
        <RefreshCw />
      </button>
      <button class="primary" :disabled="busy" @click="picker?.click()">
        <Upload />{{ busy ? "上传中…" : "上传笔记" }}
      </button>
      <input
        ref="picker"
        type="file"
        hidden
        accept=".pdf,.md,.txt"
        @change="upload"
      />
    </div>
    <div v-if="!notes.length" role="status" class="empty">
      <Files />
      <p>
        {{
          loading
            ? "正在读取笔记…"
            : failed
              ? "笔记加载失败，请刷新列表。"
              : "还没有笔记，上传第一份资料吧。"
        }}
      </p>
    </div>
    <article v-for="note in notes" :key="note.id" class="file-row">
      <span
        class="file-type"
        :data-ext="note.title.split('.').pop()?.toLowerCase()"
        >{{ note.title.split(".").pop()?.toUpperCase() }}</span
      >
      <div class="filename">
        <b>{{ note.title }}</b>
        <div>{{ note.name }} · {{ size(note.bytes) }}</div>
      </div>
      <span role="status" class="state" :class="note.state">{{
        labels[note.state] || note.state
      }}</span>
      <div class="tools">
        <button
          class="quiet"
          :aria-pressed="note.liked"
          :aria-label="'点赞 ' + note.title"
          :title="note.liked ? '取消点赞' : '点赞'"
          :disabled="changing.has(note.id)"
          @click="change(note, 'like')"
        >
          <ThumbsUp />{{ note.likes }}
        </button>
        <button
          class="quiet"
          :aria-pressed="note.starred"
          :aria-label="'收藏 ' + note.title"
          :title="note.starred ? '取消收藏' : '收藏'"
          :disabled="changing.has(note.id)"
          @click="change(note, 'star')"
        >
          <Star />
        </button>
        <button
          class="quiet"
          :aria-label="'下载 ' + note.title"
          title="下载"
          @click="download(course.id, note.id, note.title).catch(error)"
        >
          <Download />
        </button>
        <button
          v-if="user?.id === course.owner || user?.id === note.author"
          class="quiet delete"
          :aria-label="'删除 ' + note.title"
          title="删除"
          :disabled="changing.has(note.id)"
          @click="change(note, 'delete')"
        >
          <Trash2 />
        </button>
      </div>
    </article>
    <p class="hint">
      支持 PDF、Markdown 和 TXT，每份最多 10
      MB。解析失败时请检查文件内容并换名上传。
    </p>
  </div>
</template>
<style scoped>
.file-row {
  display: flex;
  align-items: center;
  gap: 16px;
  border-top: 1px solid var(--line);
  padding: 18px 0;
}
.tools {
  display: flex;
  gap: 3px;
}
.tools button {
  gap: 5px;
  font-size: 14px;
}
.tools [aria-pressed="true"] {
  color: var(--accent);
  background: #edf0ff;
}
.tools [aria-pressed="true"] svg {
  fill: #c8d3ff;
}
.tools .delete:hover {
  color: #a63825;
  background: #fff0eb;
}
.file-type {
  background: #eaefff;
  color: #354edf;
  display: grid;
  place-items: center;
  border-radius: 10px;
  width: 44px;
  height: 48px;
  font-size: 12px;
  font-weight: 800;
}
.file-type[data-ext="pdf"] {
  background: #ffede9;
  color: #bb4926;
}
.file-type[data-ext="txt"] {
  background: #e3f5ef;
  color: #127755;
}
.filename {
  min-width: 0;
  flex: 1;
  overflow-wrap: anywhere;
}
.filename div {
  font-size: 13px;
  color: var(--muted);
  margin-top: 4px;
}
.state {
  font-size: 13px;
  color: #936318;
  background: #fff4d8;
  padding: 4px 10px;
  border-radius: 20px;
}
.READY {
  color: #167553;
  background: #e5f7ee;
}
.FAILED {
  color: #a63825;
  background: #fff0eb;
}
.hint {
  margin: 4px 0 0;
}
@media (max-width: 600px), (min-width: 761px) and (max-width: 850px) {
  .file-row {
    gap: 8px;
    flex-wrap: wrap;
  }
  .tools {
    width: 100%;
    justify-content: flex-end;
  }
  .file-type {
    display: none;
  }
  .state {
    padding: 3px 5px;
    font-size: 12px;
  }
}
</style>
