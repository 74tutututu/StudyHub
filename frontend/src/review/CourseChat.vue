<script setup lang="ts">
import { ref, onMounted } from "vue";
import { Send, MessagesSquare } from "lucide-vue-next";
import { api, type Turn, messageOf } from "../api";
import Citation from "./Citation.vue";

const props = defineProps<{ course: number }>();
const path = "/review/" + props.course + "/chat";
const turns = ref<Turn[]>([]);
const query = ref("");
const busy = ref(false);
const problem = ref("");
const loaded = ref(false);

async function history() {
  busy.value = true;
  problem.value = "";
  try {
    const rows: Turn[] = await api(path);
    turns.value = rows.reverse();
    loaded.value = true;
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
onMounted(history);
async function ask() {
  if (busy.value || !query.value.trim()) return;
  busy.value = true;
  problem.value = "";
  try {
    const turn: Turn = await api(path, { query: query.value.trim() });
    turns.value.unshift(turn);
    query.value = "";
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
function badRef(turn: Turn) {
  return [...turn.answer.matchAll(/\[(\d+)\]/g)].some(
    ([, ref]) => !turn.sources?.[Number(ref) - 1],
  );
}
</script>
<template>
  <div class="pane">
    <h3>向课程笔记提问</h3>
    <p class="hint">
      仅检索本课中标为「可检索」的资料。点击引用文件名查看原文。
    </p>
    <form v-if="loaded" class="query" @submit.prevent="ask">
      <input
        v-model="query"
        aria-label="问题"
        required
        maxlength="500"
        :disabled="busy"
        placeholder="例如：TCP 如何保证可靠传输？"
      />
      <button class="primary" :disabled="busy || !query.trim()">
        <Send />{{ busy ? "检索中…" : "提问" }}
      </button>
    </form>
    <p v-if="problem" role="alert">{{ problem }}</p>
    <button v-if="!loaded && problem" @click="history">重新加载</button>
    <div v-else-if="!turns.length && !busy && !problem" class="empty">
      <MessagesSquare />还没有提问记录
    </div>
    <article v-for="(turn, i) in turns" :key="turns.length - i">
      <h4>{{ turn.question }}</h4>
      <p class="answer">{{ turn.answer }}</p>
      <p v-if="badRef(turn)" role="alert">
        回答中的引用编号与资料不符，请核对原文。
      </p>
      <Citation
        v-for="(source, n) in turn.sources"
        :key="n"
        :course="course"
        :source="source"
        :index="n + 1"
      />
      <span v-if="!turn.sources?.length" class="hint"
        >本次回答没有可核对的引用。</span
      >
    </article>
  </div>
</template>
<style scoped>
article {
  border-top: 1px solid var(--line);
  margin-top: 22px;
  padding-top: 20px;
}
h4 {
  margin: 0;
  font-size: 17px;
}
.answer {
  white-space: pre-wrap;
  line-height: 1.75;
  color: #414c6d;
}
</style>
