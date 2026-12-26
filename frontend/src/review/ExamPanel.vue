<script setup lang="ts">
import { computed, ref, nextTick } from "vue";
import { ListChecks, CheckCircle2 } from "lucide-vue-next";
import {
  api,
  ApiError,
  messageOf,
  type Result,
  type Question,
  type Stats,
} from "../api";
import Citation from "./Citation.vue";
import ProgressRing from "../notes/ProgressRing.vue";

type Exam = { id: number; questions: Pick<Question, "question" | "options">[] };
const props = defineProps<{ course: number }>();
const emit = defineEmits<{ graded: [] }>();
const base = "/review/" + props.course;
const topic = ref("");
const exam = ref<Exam>();
const answers = ref<number[]>([]);
const result = ref<Result>();
const problem = ref("");
const busy = ref(false);
const retry = ref(false);
const panel = ref<HTMLElement>();
const answered = computed(() => answers.value.filter((n) => n >= 0).length);
const pending = computed(() => !!exam.value || busy.value);

async function start(isRetry = false) {
  if (pending.value || (!isRetry && !topic.value.trim())) return;
  retry.value = isRetry;
  busy.value = true;
  result.value = undefined;
  problem.value = "";
  try {
    const paper: Exam = isRetry
      ? await api(base + "/retry", undefined, "POST")
      : await api(base + "/exams", { query: topic.value.trim() });
    if (
      !Number.isSafeInteger(paper?.id) ||
      paper.id <= 0 ||
      !Array.isArray(paper.questions) ||
      !paper.questions.length ||
      paper.questions.length > 5 ||
      (!isRetry && paper.questions.length !== 5) ||
      paper.questions.some(
        (q) =>
          typeof q?.question !== "string" ||
          !q.question.trim() ||
          !Array.isArray(q.options) ||
          q.options.length !== 4 ||
          q.options.some(
            (option) => typeof option !== "string" || !option.trim(),
          ) ||
          "correctAnswer" in q ||
          "explanation" in q,
      )
    )
      throw Error("试卷格式有误，请重新生成");
    exam.value = paper;
    answers.value = paper.questions.map(() => -1);
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
defineExpose({ pending, start });
async function grade(id: number): Promise<Result> {
  try {
    const graded: Result = await api(base + "/exams/" + id, answers.value);
    if (graded?.id !== id) throw Error("未收到本次考试成绩，请重试");
    return graded;
  } catch (e) {
    if (e instanceof ApiError && e.status < 500 && e.status !== 409) throw e;
    // The transaction may already have committed. Do not blindly submit again.
    const stats: Stats = await api(base + "/stats");
    const saved = stats.results.find((r) => r.id === id);
    if (!saved) throw e;
    return saved;
  }
}
async function submit() {
  if (
    !exam.value ||
    busy.value ||
    answered.value !== exam.value.questions.length
  )
    return;
  busy.value = true;
  problem.value = "";
  try {
    result.value = await grade(exam.value.id);
    exam.value = undefined;
    emit("graded");
    await nextTick();
    if (panel.value?.getClientRects().length) panel.value.focus();
  } catch (e) {
    problem.value = messageOf(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div ref="panel" tabindex="-1" class="pane exam">
    <template v-if="result">
      <div class="row">
        <h3>
          <CheckCircle2 />答对 {{ result.score }} /
          {{ result.questions.length }} 题
        </h3>
        <button @click="result = undefined">新建考试</button>
      </div>
      <details
        v-for="(q, i) in result.questions"
        :key="i"
        class="graded"
        :open="q.correctAnswer !== result.answers[i]"
      >
        <summary>
          <b :class="{ miss: q.correctAnswer !== result.answers[i] }">{{
            q.correctAnswer === result.answers[i] ? "正确" : "答错"
          }}</b>
          {{ i + 1 }}. {{ q.question }}
        </summary>
        <p>
          你的选择：{{ q.options[result.answers[i]] }}　正确答案：{{
            q.options[q.correctAnswer]
          }}
        </p>
        <div>{{ q.explanation }}</div>
        <Citation :course="course" :source="q.source" />
      </details>
    </template>
    <form v-else-if="exam" @submit.prevent="submit">
      <div class="row">
        <h3>{{ retry ? "错题重练" : "单选练习" }}</h3>
        <ProgressRing :value="answered / exam.questions.length" />
        <span>已答 {{ answered }} / {{ exam.questions.length }}</span>
      </div>
      <fieldset v-for="(q, i) in exam.questions" :key="i" :disabled="busy">
        <legend>{{ i + 1 }}. {{ q.question }}</legend>
        <label
          v-for="(option, k) in q.options"
          :key="k"
          :class="{ chosen: answers[i] === k }"
        >
          <input
            type="radio"
            :name="'q' + i"
            :value="k"
            v-model="answers[i]"
            required
          />
          {{ "ABCD"[k] }}. {{ option }}
        </label>
      </fieldset>
      <button
        class="primary"
        :disabled="busy || answered !== exam.questions.length"
      >
        {{ busy ? "交卷中…" : "交卷" }}
      </button>
    </form>
    <template v-else>
      <h3>{{ busy && retry ? "正在整理错题…" : "从课程笔记出题" }}</h3>
      <p class="hint">
        输入一个复习主题，生成五道单选题。交卷后查看得分、解析与引用。
      </p>
      <form class="query" @submit.prevent="start()">
        <input
          v-model="topic"
          aria-label="复习主题"
          required
          maxlength="500"
          placeholder="例如：传输层协议"
          :disabled="busy"
        />
        <button class="primary" :disabled="busy || !topic.trim()">
          <ListChecks />{{ busy ? "生成中…" : "生成试卷" }}
        </button>
      </form>
    </template>
    <p v-if="problem" role="alert">{{ problem }}</p>
  </div>
</template>
<style scoped>
.exam:focus {
  outline: none;
}
fieldset {
  border: 0;
  padding: 0;
  margin: 24px 0;
  min-width: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
legend {
  font-weight: 600;
  padding: 0 0 12px;
  max-width: 100%;
}
label {
  display: flex;
  align-items: center;
  gap: 10px;
  border-radius: 10px;
  border: 1px solid var(--line);
  padding: 12px;
  cursor: pointer;
}
.chosen,
label:hover {
  border-color: #8190f7;
  background: #f3f5ff;
}
input[type="radio"] {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  accent-color: var(--accent);
  margin: 0;
}
.graded {
  padding: 18px 0;
  border-top: 1px solid var(--line);
}
.graded summary {
  cursor: pointer;
  font-weight: 600;
}
.graded b {
  color: #147550;
  margin-right: 8px;
}
.graded .miss {
  color: #ac3d22;
}
@media (max-width: 580px) {
  fieldset {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
