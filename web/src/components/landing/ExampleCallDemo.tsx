import { Pause, Play, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

type Turn = { speaker: "ai" | "user"; text: string; t: number };

const transcripts: Record<string, Turn[]> = {
  uz: [
    { speaker: "ai",   text: "Assalomu alaykum! Inter Nation oquv markazi. Sizga qanday yordam bera olaman?", t: 0 },
    { speaker: "user", text: "Salom, men bugungi darsga kelolmayman.", t: 5 },
    { speaker: "ai",   text: "Tushundim. Sababini ayta olasizmi?", t: 9 },
    { speaker: "user", text: "Kasal bolib qoldim.", t: 13 },
    { speaker: "ai",   text: "Sog'aysiz, tashvishlanmang. Darsni yozib qoyamiz, ertaga qoshimcha materialni Telegram orqali yuboramiz.", t: 16 },
    { speaker: "user", text: "Rahmat!", t: 23 },
    { speaker: "ai",   text: "Sog'lom boling, salomat boling. Xayr.", t: 25 },
  ],
  ru: [
    { speaker: "ai",   text: "Здравствуйте! Учебный центр Inter Nation. Чем могу помочь?", t: 0 },
    { speaker: "user", text: "Здравствуйте, не смогу прийти на сегодняшнее занятие.", t: 5 },
    { speaker: "ai",   text: "Понятно. Можете назвать причину?", t: 9 },
    { speaker: "user", text: "Заболел.", t: 13 },
    { speaker: "ai",   text: "Выздоравливайте. Урок запишем, дополнительные материалы пришлём в Telegram.", t: 16 },
    { speaker: "user", text: "Спасибо!", t: 23 },
    { speaker: "ai",   text: "Будьте здоровы. До свидания.", t: 25 },
  ],
  en: [
    { speaker: "ai",   text: "Hello! Inter Nation school. How can I help you?", t: 0 },
    { speaker: "user", text: "Hi, I can't make it to today's class.", t: 5 },
    { speaker: "ai",   text: "I see. May I ask the reason?", t: 9 },
    { speaker: "user", text: "I got sick.", t: 13 },
    { speaker: "ai",   text: "Get well soon. We'll record the lesson and send notes via Telegram.", t: 16 },
    { speaker: "user", text: "Thanks!", t: 23 },
    { speaker: "ai",   text: "Take care. Goodbye.", t: 25 },
  ],
};

const TOTAL = 28;
const AUDIO_URL = "/demo/sample-call.mp3";

export function ExampleCallDemo() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language?.startsWith("ru") ? "ru" : i18n.language?.startsWith("en") ? "en" : "uz";
  const turns = transcripts[lang];

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [now, setNow] = useState(0);
  const [audioOk, setAudioOk] = useState(true);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => {
      setNow((n) => {
        if (n >= TOTAL) {
          setPlaying(false);
          return TOTAL;
        }
        return n + 0.25;
      });
    }, 250);
    return () => clearInterval(id);
  }, [playing]);

  const toggle = () => {
    if (audioRef.current && audioOk) {
      if (playing) audioRef.current.pause();
      else audioRef.current.play().catch(() => setAudioOk(false));
    }
    setPlaying(!playing);
  };

  const visible = turns.filter((tr) => tr.t <= now);
  const pct = Math.min(100, (now / TOTAL) * 100);

  return (
    <div className="rounded-2xl border bg-card shadow-sm overflow-hidden">
      <div className="bg-gradient-to-br from-primary/10 to-transparent p-6 border-b">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-semibold text-lg">{t("landing.demo_title")}</h3>
            <p className="text-sm text-muted-foreground">{t("landing.demo_sub")}</p>
          </div>
          <Button onClick={toggle} size="lg" variant="default">
            {playing ? <Pause className="h-5 w-5 mr-2" /> : <Play className="h-5 w-5 mr-2" />}
            {playing ? t("landing.demo_pause") : t("landing.demo_play")}
          </Button>
        </div>
        <div className="h-2 bg-background rounded-full overflow-hidden">
          <div className="h-full bg-primary transition-all" style={{ width: `${pct}%` }} />
        </div>
        <div className="flex justify-between text-xs text-muted-foreground mt-1">
          <span>{Math.floor(now)}s</span>
          <span>{TOTAL}s</span>
        </div>
        <audio
          ref={audioRef}
          src={AUDIO_URL}
          onEnded={() => setPlaying(false)}
          onError={() => setAudioOk(false)}
          preload="none"
        />
      </div>
      <div className="p-6 space-y-3 max-h-[420px] overflow-auto">
        {visible.map((tr, i) => (
          <div key={i} className={`flex gap-3 ${tr.speaker === "user" ? "flex-row-reverse" : ""}`}>
            <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
              tr.speaker === "ai" ? "bg-primary text-primary-foreground" : "bg-muted"
            }`}>
              {tr.speaker === "ai" ? "AI" : <User className="h-4 w-4" />}
            </div>
            <div className={`max-w-[75%] rounded-2xl px-4 py-2 text-sm ${
              tr.speaker === "ai" ? "bg-primary/10" : "bg-muted"
            }`}>
              {tr.text}
            </div>
          </div>
        ))}
        {!visible.length && (
          <p className="text-center text-sm text-muted-foreground py-8">
            <Badge variant="secondary">▶ {t("landing.demo_play")}</Badge>
          </p>
        )}
      </div>
    </div>
  );
}
