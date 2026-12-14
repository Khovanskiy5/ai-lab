<script setup lang="ts">
import TermHint from "../../../tutorial/ui/term-hint.vue";
import type { Config } from "../../model/builder";
import BuilderGraph from "./builder-graph.vue";

const draft = defineModel<Config>({ required: true });
const dimensions = {
    width: { name: "width", title: "Ширина" },
    heads: { name: "attention", title: "Головы" },
    context: { name: "context", title: "Контекст" },
    layers: { name: "layer", title: "Блоки" },
    mlp: { name: "mlp", title: "Ширина MLP" },
} as const;
const training = [
    { name: "rate", title: "Скорость", min: 0.0001, max: 0.1, step: "any" },
    { name: "dropout", title: "Dropout", min: 0, max: 0.5, step: "any" },
    { name: "seed", title: "Зерно", min: 0, max: 99999, step: "1" },
] as const;
</script>

<template>
    <h3 class="group-title">Устройство</h3>
    <div class="settings">
        <template
            v-for="(options, key) in {
                width: [8, 16, 24, 32, 48, 64],
                heads: [1, 2, 4, 8],
                context: [1, 2, 4, 8, 16, 32],
                layers: [1, 2, 3, 4],
                mlp: [8, 16, 32, 48, 64, 96, 128, 192],
            }"
            :key="key"
        >
            <div v-if="key !== 'layers' || !draft.blocks" class="setting">
                <TermHint :name="dimensions[key].name" />
                <label
                    >{{ dimensions[key].title }}
                    <select
                        v-model="draft[key]"
                        :disabled="key === 'heads' && !draft.blocks && !draft.attention"
                    >
                        <option v-for="n in options" :key="n" :value="n">{{ n }}</option>
                    </select>
                </label>
            </div>
        </template>
        <div class="setting">
            <TermHint name="activation" /><label
                >Активация<select v-model="draft.activation">
                    <option v-for="fn in ['GELU', 'ReLU', 'SiLU', 'Tanh']" :key="fn">
                        {{ fn }}
                    </option>
                </select>
            </label>
        </div>
    </div>
    <div v-if="!draft.blocks" class="switches">
        <label><input v-model="draft.attention" type="checkbox" /> Причинное внимание</label>
        <label
            ><input v-model="draft.residual" type="checkbox" /> Остаточные связи (x + ветвь)</label
        >
    </div>
    <BuilderGraph v-model="draft" />
    <h3 class="group-title">Обучение</h3>
    <div class="settings">
        <div class="setting">
            <TermHint name="optimizer" /><label
                >Оптимизатор<select v-model="draft.optimizer">
                    <option>SGD</option>
                    <option>Adam</option>
                    <option>AdamW</option>
                </select>
            </label>
        </div>
        <div v-for="item in training" :key="item.name" class="setting">
            <TermHint :name="item.name" />
            <label
                >{{ item.title
                }}<input
                    v-model.number="draft[item.name]"
                    type="number"
                    :min="item.min"
                    :max="item.max"
                    :step="item.step"
                    required
            /></label>
        </div>
    </div>
</template>

<style scoped>
.group-title {
    margin: 18px 0 8px;
}
.settings {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
}
.setting {
    min-inline-size: 0;
}
.setting .hint {
    float: right;
}
.setting label {
    display: block;
    line-height: 2rem;
}
.setting select,
.setting input {
    display: block;
    line-height: 1.5;
    margin-block-start: 0.25rem;
}

.switches {
    display: grid;
    gap: 0.5rem;
}
.settings input,
.settings select {
    width: 100%;
    min-width: 0;
    color: var(--color-ink);
    background-color: var(--color-paper);
    min-height: 40px;
}
.switches {
    margin-top: 14px;
}
@media (max-width: 940px) {
    .settings {
        grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    }
}
</style>
