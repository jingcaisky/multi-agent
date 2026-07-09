"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, FileText, FolderOpen, HardDrive, Upload } from "lucide-react";
import { toast } from "sonner";

import { BrandIcon } from "@/components/marketing/brand-icon";
import { Button } from "@/components/ui";
import { cn } from "@/lib/utils";

import { OnboardingShell } from "./onboarding-shell";

type Choice = "upload" | "gdrive" | "skip" | null;

export function StepData() {
  const router = useRouter();
  const [choice, setChoice] = useState<Choice>(null);
  const [filename, setFilename] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = (file: File | null) => {
    if (!file) return;
    setUploading(true);
    setFilename(file.name);
    // 这里不会真正上传，入门流程只是一个体验预览。
    // 真正的上传界面在 /rag。这里先给出提示，再继续。
    setTimeout(() => {
      setUploading(false);
      toast.success(`${file.name} 已加入索引队列`);
    }, 600);
  };

  const handleNext = () => {
    router.push("/onboarding/team");
  };

  return (
    <OnboardingShell
      step="data"
      title="连接你的数据"
      description="上传一份文档，让回答基于团队知识；也可以先跳过，稍后再添加。"
    >
      <div className="grid gap-3">
        <ChoiceCard
          icon={Upload}
          title="上传文件"
          description="PDF、DOCX、MD 或 TXT，最大 50 MB"
          selected={choice === "upload"}
          onClick={() => {
            setChoice("upload");
            fileInputRef.current?.click();
          }}
          accent
        />
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          accept=".pdf,.docx,.md,.txt"
          onChange={(e) => handleFile(e.target.files?.[0] ?? null)}
        />
        <ChoiceCard
          brandIcon="gdrive"
          title="从 Google 云端硬盘同步"
          description="连接文件夹，变更后自动重新索引"
          selected={choice === "gdrive"}
          onClick={() => {
            setChoice("gdrive");
            toast.info("云端硬盘同步在 /rag → 数据源 中配置");
          }}
        />
        <ChoiceCard
          icon={HardDrive}
          title="暂时跳过"
          description="你可以随时从知识库添加数据源"
          selected={choice === "skip"}
          onClick={() => setChoice("skip")}
        />
      </div>

      {filename && (
        <div className="border-border bg-muted mt-4 flex items-center gap-3 rounded-xl border px-4 py-3 text-sm">
          <FileText className="text-muted-foreground h-4 w-4" />
          <span className="text-foreground flex-1 truncate font-mono text-xs">{filename}</span>
          <span className="text-muted-foreground text-[11px] font-medium tracking-wide uppercase">
            {uploading ? "排队中…" : "已就绪"}
          </span>
        </div>
      )}

      <Button size="lg" className="mt-8" onClick={handleNext}>
        继续
        <ArrowRight className="h-4 w-4" />
      </Button>
    </OnboardingShell>
  );
}

function ChoiceCard({
  icon: Icon,
  brandIcon,
  title,
  description,
  selected,
  onClick,
  accent,
}: {
  icon?: typeof FolderOpen;
  brandIcon?: "gdrive";
  title: string;
  description: string;
  selected?: boolean;
  onClick: () => void;
  accent?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "bg-card flex w-full items-center gap-4 rounded-xl border p-5 text-left transition-colors",
        selected ? "border-foreground" : "border-border hover:border-foreground/30",
      )}
    >
      <div
        className={cn(
          "flex h-11 w-11 shrink-0 items-center justify-center rounded-lg",
          accent || selected ? "bg-foreground text-background" : "bg-muted text-foreground",
        )}
      >
        {Icon && <Icon className="h-5 w-5" />}
        {brandIcon && <BrandIcon name={brandIcon} className="h-5 w-5" aria-hidden />}
      </div>
      <div className="flex-1">
        <p className="text-foreground text-base font-semibold">{title}</p>
        <p className="text-muted-foreground mt-0.5 text-sm">{description}</p>
      </div>
    </button>
  );
}
