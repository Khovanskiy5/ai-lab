import { inject, type InjectionKey, provide } from "vue";

import { selection } from "./selection";
import { session } from "./session";
import { type State, state } from "./state";

type Viewer = State & ReturnType<typeof selection> & { isDemo: boolean };
const key: InjectionKey<Viewer> = Symbol("recording");

export function offline(): void {
    const data = state();
    provide(key, { ...data, ...selection(data), isDemo: true });
}

export function viewer(): Viewer {
    return inject(key, null) ?? { ...session(), isDemo: false };
}
