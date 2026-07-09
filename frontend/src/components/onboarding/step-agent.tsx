"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Check } from "lucide-react";

import { Button } from "@/components/ui";
import { cn } from "@/lib/utils";

import { OnboardingShell } from "./onboarding-shell";

interface AgentOption {
  id: string;
  name: string;
  tagline: string;
  description: string;
  recommended?: boolean;
}

const AGENTS: AgentOption[] = [
  {
    id: "pydantic_ai",
    name: "PydanticAI",
    tagline: "类型安全、快速、偏意见式",
    description: "最佳默认选择，拥有类型化工具、结构化输出和 Logfire 观测。",
    recommended: true,
  },
  {
    id: "langgraph",
    name: "LangGraph",
    tagline: "有状态图，复杂流程",
    description: "适合带分支逻辑和持久状态的多步智能体。",
  },
  {
    id: "deepagents",
    name: "DeepAgents",
    tagline: "长程规划",
    description: "专为跨越多次工具调用的自主任务而设计。",
  },
];

export function StepAgent() {
  const router = useRouter();
  const [selected, setSelected] = useState<string>(
    () => AGENTS.find((a) => a.recommended)?.id ?? AGENTS[0]!.id,
  );

  const handleNext = () => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem("onboarding.agent", selected);
    }
    router.push("/onboarding/data");
  };

  return (
    <OnboardingShell
      step="agent"
      title="选择你的智能体框架"
      description="每个方案都已接好流式输出、工具调用和可观测性，之后也可以切换。"
    >
      <div className="grid gap-3 sm:grid-cols-2">
        {AGENTS.map((agent) => {
          const isSelected = selected === agent.id;
          return (
            <button
              key={agent.id}
              type="button"
              onClick={() => setSelected(agent.id)}
              className={cn(
                "bg-card relative flex flex-col gap-2 rounded-xl border p-5 text-left transition-colors",
                isSelected
                  ? "border-foreground"
                  : "border-border hover:border-foreground/30",
              )}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-foreground text-base font-semibold">{agent.name}</p>
                  <p className="text-muted-foreground text-xs">{agent.tagline}</p>
                </div>
                <span
                  className={cn(
                    "flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-colors",
                    isSelected
                      ? "border-foreground bg-foreground text-background"
                      : "border-border",
                  )}
                >
                  {isSelected && <Check className="h-3 w-3" />}
                </span>
              </div>
              <p className="text-muted-foreground mt-1 text-sm leading-relaxed">
                {agent.description}
              </p>
              {agent.recommended && (
                <span className="bg-muted text-foreground border-border absolute -top-2 right-4 rounded-full border px-2 py-0.5 text-[10px] font-semibold tracking-wide uppercase">
                推荐
                </span>
              )}
            </button>
          );
        })}
      </div>

      <Button size="lg" className="mt-8" onClick={handleNext}>
        继续
        <ArrowRight className="h-4 w-4" />
      </Button>
    </OnboardingShell>
  );
}
