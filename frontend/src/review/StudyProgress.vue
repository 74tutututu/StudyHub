<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import {
  RotateCcw,
  BookmarkCheck,
  ChartColumn,
  Lightbulb,
} from "lucide-vue-next";
import { api, messageOf, type Stats } from "../api";
import Citation from "./Citation.vue";
import ProgressRing from "../notes/ProgressRing.vue";

const props = defineProps<{
  course: number;
  wrongOnly: boolean;
  pending: boolean;
}>();
defineEmits<{ retry: [] }>();
const stats = ref<Stats>();
const problem = ref("");
const advice = ref("");
const adviceError = ref("");
const requesting = ref(false);
async function suggest() {
  if (requesting.value) return;
  requesting.value = true;
  adviceError.value = "";
  try {
    const response = await api(
      "/review/" + props.course + "/advice",
      undefined,
      "POST",
    );
    if (!response?.advice?.trim()) throw Error("暂未生成建议，请稍后重试");
    advice.value = response.advice;
  } catch (e) {
    adviceError.value = messageOf(e);
  } finally {
    requesting.value = false;
  }
}
const rate = computed(() =>
  stats.value?.count ? stats.value.correct / stats.value.count : 0,
);
async function load() {
  problem.value = "";
  try {
    stats.value = await api("/review/" + props.course + "/stats");
  } catch (e) {
    problem.value = messageOf(e);
  }
}
onMounted(load);
</script>
<template>
  <div class="pane">
    <template v-if="problem">
      <p role="alert">{{ problem }}</p>
      <button @click="load">重试</button>
    </template>
    <p v-else-if="!stats" role="status">正在读取学习记录…</p>
    <template v-else-if="wrongOnly">
      <div class="row">
        <h3>
          待练错题 <span class="count">{{ stats.wrong.length }}</span>
        </h3>
        <button
          v-if="stats.wrong.length && !advice"
          :disabled="requesting"
          @click="suggest"
        >
          <Lightbulb />{{ requesting ? "生成中…" : "复习建议" }}
        </button>
        <button
          class="primary"
          v-if="stats.wrong.length"
          :disabled="pending"
          @click="$emit('retry')"
        >
          <RotateCcw />开始重练
        </button>
      </div>
      <div v-if="!stats.wrong.length" class="empty">
        <BookmarkCheck />暂无待练错题
      </div>
      <p v-else class="hint">
        {{
          pending
            ? "请先在模拟考试中完成当前试卷。"
            : "每次最多重练五题，答对后会从待练列表移除。"
        }}
      </p>
      <p v-if="adviceError" role="alert">{{ adviceError }}</p>
      <div v-if="advice" role="status" class="advice">
        <strong>复习建议</strong>{{ advice }}
      </div>
      <details v-for="(q, i) in stats.wrong" :key="i">
        <summary>{{ i + 1 }}. {{ q.question }}</summary>
        <p>正确答案：{{ q.options[q.correctAnswer] }}</p>
        <div>{{ q.explanation }}</div>
        <Citation :course="course" :source="q.source" />
      </details>
    </template>
    <template v-else>
      <div class="row">
        <h3>本课学习统计</h3>
        <span class="hint">{{
          stats.mode === "offline" ? "离线练习" : "在线练习"
        }}</span>
      </div>
      <div v-if="!stats.count" class="empty">
        <ChartColumn />完成一次考试后即可查看统计。
      </div>
      <template v-else>
        <div class="summary">
          <ProgressRing :size="62" :stroke="6" :value="rate" />
          <div>
            <strong>{{ Math.round(rate * 100) }}%</strong>正确率
          </div>
          <div>
            <strong>{{ stats.correct }} / {{ stats.count }}</strong
            >累计答对
          </div>
          <div>
            <strong>{{ stats.wrong.length }}</strong>待练错题
          </div>
        </div>
        <p>待复习知识点：{{ stats.topics.join("、") || "暂无" }}</p>
        <h3>交卷记录</h3>
        <details v-for="r in stats.results" :key="r.id">
          <summary>
            {{ new Date(r.submitted).toLocaleString("zh-CN") }}　答对
            {{ r.score }} / {{ r.questions.length }} 题
          </summary>
          <p v-for="(q, i) in r.questions" :key="i">
            {{ i + 1 }}. {{ q.question }}<br />你的选择：{{
              q.options[r.answers[i]]
            }}　正确答案：{{ q.options[q.correctAnswer] }}
          </p>
        </details>
      </template>
    </template>
  </div>
</template>
<style scoped>
.advice {
  white-space: pre-line;
  line-height: 1.7;
  margin-bottom: 16px;
  padding: 14px 18px;
  border-radius: 12px;
  background: #f3f5ff;
}
.advice strong {
  font-size: 15px;
}
.summary {
  display: flex;
  align-items: center;
  gap: 16px;
  background: #f3f5ff;
  padding: 20px;
  border-radius: 12px;
  color: #4c5a80;
  font-size: 14px;
}
.summary div {
  flex: 1;
}
strong {
  display: block;
  color: #243680;
  font-size: 24px;
}
details {
  border-top: 1px solid var(--line);
  padding: 16px 0;
}
summary {
  cursor: pointer;
  font-weight: 600;
}
@media (max-width: 550px) {
  .summary {
    gap: 8px;
    padding: 12px;
    font-size: 12px;
  }
  .summary svg {
    display: none;
  }
  strong {
    font-size: 18px;
  }
}
</style>
