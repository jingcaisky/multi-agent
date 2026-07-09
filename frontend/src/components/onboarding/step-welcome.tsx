"use client";

import { useRouter } from "next/navigation";
import { ArrowRight, Database, MessageSquare, Users } from "lucide-react";

import { Button } from "@/components/ui";
import { useAuth } from "@/hooks";

import { OnboardingShell } from "./onboarding-shell";

const PERKS = [
  {
    icon: MessageSquare,
    title: "选择你的智能体",
    description: "挑选驱动助手的框架。",
  },
  {
    icon: Database,
    title: "连接你的数据",
    description: "上传文档或从云端硬盘同步，我们会为你建立索引。",
  },
  {
    icon: Users,
    title: "邀请你的团队",
    description: "把队友拉进来，大家的对话就能保持同步。",
  },
];

export function StepWelcome() {
  const router = useRouter();
  const { user } = useAuth();

  return (
    <OnboardingShell
      step="welcome"
      title={user?.full_name ? `欢迎你，${user.full_name.split(" ")[0]}。` : "欢迎加入。"}
      description="我们会在 2 分钟内帮你完成设置。你也可以跳过任一步，之后再回来。"
    >
      <ul className="space-y-3">
        {PERKS.map((perk) => (
          <li
            key={perk.title}
            className="border-border bg-card flex items-start gap-4 rounded-xl border p-5"
          >
            <div className="bg-muted text-foreground flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
              <perk.icon className="h-4 w-4" />
            </div>
            <div className="flex-1">
              <p className="text-foreground text-base font-semibold">{perk.title}</p>
              <p className="text-muted-foreground mt-0.5 text-sm">{perk.description}</p>
            </div>
          </li>
        ))}
      </ul>

      <Button size="lg" className="mt-8" onClick={() => router.push("/onboarding/agent")}>
        开始
        <ArrowRight className="h-4 w-4" />
      </Button>
    </OnboardingShell>
  );
}
