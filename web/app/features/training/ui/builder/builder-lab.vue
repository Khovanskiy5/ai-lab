<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../../contracts/workspace";
import { rebuilt, snapshot } from "../../model/builder";
import BuilderForm from "./builder-form.vue";
import BuilderGeneralization from "./builder-generalization.vue";
import BuilderHistory from "./builder-history.vue";
import BuilderInspection from "./builder-inspection.vue";
import BuilderProbe from "./builder-probe.vue";
import BuilderSteps from "./builder-steps.vue";
import BuilderTimeline from "./builder-timeline.vue";

const { signal = null, ...status } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();

const form = useTemplateRef<InstanceType<typeof BuilderForm>>("form");
const result = computed(() => (snapshot(signal) ? signal : undefined));
const disabled = computed(() => !status.ready || status.pending || !status.active);
const revision = ref(0);
const playing = ref(false);
const locked = computed(() => disabled.value || playing.value);
function request(options: Record<string, unknown>): void {
    if (!disabled.value) {
        emit("request", options);
    }
}
function reset(): void {
    form.value?.reset();
}
watch(result, (model, previous) => {
    if (rebuilt(model, previous)) {
        revision.value++;
    }
});
</script>

<template>
    <div class="builder" :aria-busy="status.pending">
        <section class="intro">
            <h2>Соберите модель и проверьте, чему она научится</h2>
            <p>
                Модель угадывает последнее слово фразы или результат операции по двум числам. Здесь
                работают новые веса на CPU, не Qwen. При разрыве связи обучение сбросится.
            </p>
        </section>
        <div class="columns">
            <BuilderForm ref="form" :result="result" :disabled="locked" @request="request" />
            <div v-if="result" class="experiment">
                <BuilderSteps :result="result" :disabled="locked" @request="request" />
                <BuilderGeneralization
                    v-if="result.test"
                    :test="result.test"
                    :history="result.history"
                    :count="result.predictions.length"
                />
                <BuilderTimeline
                    v-if="result.timeline"
                    v-model="playing"
                    :result="result"
                    :disabled="disabled"
                    :active="status.active"
                    @request="request"
                />
                <BuilderProbe :key="revision" :result="result" />
                <BuilderHistory v-if="!result.test" :history="result.history" />
            </div>
            <div v-else>
                <section>
                    <h3>Сможет ли модель отличить кота от пса?</h3>
                    <p>
                        В примере после «любит» возможны два слова. Чтобы выбрать правильное, нужно
                        вспомнить начало фразы.
                    </p>
                    <ol>
                        <li>Соберите модель. Её первый прогноз основан на случайных весах.</li>
                        <li>
                            Пройдите три фазы одного шага. Проследите за весом, который отвечает за
                            слово «рыбу».
                        </li>
                        <li>Сделайте ещё десять шагов. Запишите число верных ответов.</li>
                        <li>
                            Отключите внимание или уменьшите контекст до одного слова. Соберите
                            заново и повторите опыт.
                        </li>
                    </ol>
                    <p>
                        Без внимания последняя позиция знает только своё слово и номер. У «кот
                        любит» и «пёс любит» они совпадают.
                    </p>
                    <button type="button" :disabled="locked" @click="reset">
                        Начать с примера
                    </button>
                </section>
            </div>
        </div>
        <BuilderInspection
            v-if="result"
            :key="revision"
            :result="result"
            :disabled="locked"
            @request="request"
        />
    </div>
</template>

<style scoped>
.builder {
    min-width: 0;
}
.intro p {
    margin-bottom: 0;
}
.columns {
    display: grid;
    grid-template-columns: minmax(290px, 30%) minmax(0, 1fr);
    align-items: start;
    gap: 12px;
}
.columns > * {
    min-width: 0;
}
li + li {
    margin-top: 10px;
}
@media (max-width: 940px) {
    .columns {
        grid-template-columns: minmax(0, 1fr);
        gap: 0;
    }
}
</style>
