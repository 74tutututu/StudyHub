<script setup lang="ts">
import { FileText, Download } from "lucide-vue-next";
import { download, error, type Source } from "../api";
defineProps<{ source: Source; course: number; index?: number }>();
</script>
<template>
  <details
    v-if="source?.title && source?.text && source.note > 0"
    class="citation"
  >
    <summary>
      <FileText /><span v-if="index">[{{ index }}]</span>{{ source.title }}
    </summary>
    <blockquote>{{ source.text }}</blockquote>
    <button @click="download(course, source.note, source.title).catch(error)">
      <Download />下载原文
    </button>
  </details>
  <p v-else role="alert">引用信息不完整，请核对课程笔记。</p>
</template>
<style scoped>
.citation {
  background: #f6f8ff;
  border-radius: 10px;
  margin-top: 8px;
  padding: 12px 16px;
  font-size: 14px;
}
summary {
  cursor: pointer;
  color: #3547b2;
  font-weight: 600;
}
summary svg {
  vertical-align: middle;
  margin: 0 6px;
}
summary span {
  margin-right: 6px;
}
blockquote {
  border-left: 3px solid #bac4fb;
  padding-left: 12px;
  margin: 14px 0;
  white-space: pre-wrap;
}
button {
  font-size: 13px;
  padding: 6px 10px;
}
</style>
