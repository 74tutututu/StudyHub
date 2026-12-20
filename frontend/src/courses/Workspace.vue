<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";
import { Upload, Download, RefreshCw } from "lucide-vue-next";
import { api, error, download, type Course, type Note } from "../api";
const props = defineProps<{ course: Course }>();
const path = "/api/courses/" + props.course.id + "/notes";
const notes = ref<Note[]>([]),
  busy = ref(false);
const labels: Record<string, string> = {
  QUEUED: "排队中",
  PENDING: "解析中",
  READY: "可检索",
  FAILED: "解析失败",
};
let timer: number | undefined;
let closed = false;
async function refresh() {
  window.clearTimeout(timer);
  try {
    notes.value = await api(path);
    if (
      !closed &&
      notes.value.some((n) => ["PENDING", "QUEUED"].includes(n.state))
    )
      timer = window.setTimeout(refresh, 4000);
  } catch (e) {
    error(e);
  }
}
onMounted(refresh);
onUnmounted(() => {
  closed = true;
  window.clearTimeout(timer);
});
async function upload(e: Event) {
  const input = e.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  busy.value = true;
  try {
    if (file.size > 10 * 1024 * 1024) throw Error("文件大小不能超过 10 MB");
    const data = new FormData();
    data.append("file", file);
    await api(path, data);
    await refresh();
  } catch (e) {
    error(e);
  } finally {
    busy.value = false;
    input.value = "";
  }
}
</script>
<template>
  <section>
    <small>COURSE SPACE</small>
    <h2>{{ course.title }}</h2>
    <p v-if="course.code">
      课程邀请码　<strong>{{ course.code }}</strong>
    </p>
    <div class="bar">
      <h3>共享笔记 · {{ notes.length }}</h3>
      <button aria-label="刷新列表" @click="refresh"><RefreshCw /></button>
      <label class="primary"
        ><Upload />{{ busy ? "上传中…" : "上传笔记"
        }}<input
          type="file"
          hidden
          accept=".pdf,.md,.txt"
          :disabled="busy"
          @change="upload"
      /></label>
    </div>
    <p v-if="!notes.length">
      暂无笔记。支持 PDF、Markdown 和 TXT，每份最多 10 MB。
    </p>
    <article v-for="note in notes" :key="note.id">
      <div>
        <b>{{ note.title }}</b>
        <p>{{ note.name }} · {{ labels[note.state] || note.state }}</p>
      </div>
      <button @click="download(course.id, note.id, note.title).catch(error)">
        <Download />下载
      </button>
    </article>
  </section>
</template>
