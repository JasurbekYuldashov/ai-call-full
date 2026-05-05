import { useMutation } from "@tanstack/react-query";
import { Check, Loader2, PhoneCall, Workflow } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import api from "@/lib/api";

type SipForm = {
  name: string;
  host: string;
  port: number;
  username: string;
  password: string;
};
type AgentForm = { name: string; system_prompt: string; greeting_text: string };

function Stepper({ step }: { step: 0 | 1 | 2 }) {
  const { t } = useTranslation();
  const items = [
    { i: 0, label: t("onboarding.step_sip"), icon: PhoneCall },
    { i: 1, label: t("onboarding.step_agent"), icon: Workflow },
    { i: 2, label: t("onboarding.step_done"), icon: Check },
  ];
  return (
    <div className="flex items-center justify-center gap-2 mb-8">
      {items.map(({ i, label, icon: Icon }, idx) => (
        <div key={i} className="flex items-center gap-2">
          <div className={`flex h-9 w-9 items-center justify-center rounded-full border-2 ${
            step >= i ? "bg-primary text-primary-foreground border-primary" : "border-muted-foreground/30"
          }`}>
            <Icon className="h-4 w-4" />
          </div>
          <span className={`text-sm ${step >= i ? "font-medium" : "text-muted-foreground"}`}>{label}</span>
          {idx < items.length - 1 && <div className="w-8 h-px bg-muted-foreground/30 mx-2" />}
        </div>
      ))}
    </div>
  );
}

export function OnboardingPage() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [step, setStep] = useState<0 | 1 | 2>(0);
  const [trunkId, setTrunkId] = useState<number | null>(null);

  const [sip, setSip] = useState<SipForm>({
    name: "Default", host: "", port: 5060, username: "", password: "",
  });
  const [agent, setAgent] = useState<AgentForm>({
    name: "Birinchi agent", system_prompt: "", greeting_text: "",
  });

  const createTrunk = useMutation({
    mutationFn: async () => (await api.post("/sip-trunks", sip)).data,
    onSuccess: (d) => {
      setTrunkId(d.id);
      toast.success(t("common.save"));
    },
    onError: () => toast.error(t("onboarding.sip_test_fail")),
  });

  const testTrunk = useMutation({
    mutationFn: async () => {
      const id = trunkId ?? (await createTrunk.mutateAsync()).id;
      return (await api.post(`/sip-trunks/${id}/test`)).data;
    },
    onSuccess: (d) => {
      if (d.ok) toast.success(t("onboarding.sip_test_ok"));
      else toast.error(`${t("onboarding.sip_test_fail")}: ${d.message}`);
    },
  });

  const createAgent = useMutation({
    mutationFn: async () => (await api.post("/agents", agent)).data,
    onSuccess: () => {
      setStep(2);
      toast.success(t("common.save"));
    },
  });

  return (
    <div className="min-h-screen bg-muted/30 py-12 px-4">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-3xl font-bold text-center mb-8">{t("onboarding.title")}</h1>
        <Stepper step={step} />
        <Card>
          {step === 0 && (
            <>
              <CardHeader>
                <CardTitle>{t("onboarding.step_sip")}</CardTitle>
                <CardDescription>{t("onboarding.sip_intro")}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-3 gap-4">
                  <div className="col-span-2 space-y-2">
                    <Label>{t("onboarding.sip_host")}</Label>
                    <Input value={sip.host} onChange={(e) => setSip({ ...sip, host: e.target.value })} placeholder="pbx.example.com" />
                  </div>
                  <div className="space-y-2">
                    <Label>{t("onboarding.sip_port")}</Label>
                    <Input type="number" value={sip.port} onChange={(e) => setSip({ ...sip, port: Number(e.target.value) })} />
                  </div>
                </div>
                <div className="space-y-2">
                  <Label>{t("onboarding.sip_username")}</Label>
                  <Input value={sip.username} onChange={(e) => setSip({ ...sip, username: e.target.value })} />
                </div>
                <div className="space-y-2">
                  <Label>{t("onboarding.sip_password")}</Label>
                  <Input type="password" value={sip.password} onChange={(e) => setSip({ ...sip, password: e.target.value })} />
                </div>
                <div className="flex gap-3 pt-2">
                  <Button variant="outline" onClick={() => testTrunk.mutate()} disabled={testTrunk.isPending || createTrunk.isPending || !sip.host}>
                    {(testTrunk.isPending || createTrunk.isPending) && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                    {t("common.test")}
                  </Button>
                  <Button
                    onClick={async () => {
                      if (!trunkId) await createTrunk.mutateAsync();
                      setStep(1);
                    }}
                    disabled={!sip.host || !sip.username || !sip.password}
                  >
                    {t("common.next")}
                  </Button>
                </div>
              </CardContent>
            </>
          )}

          {step === 1 && (
            <>
              <CardHeader>
                <CardTitle>{t("onboarding.step_agent")}</CardTitle>
                <CardDescription>{t("onboarding.agent_intro")}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>{t("auth.full_name")}</Label>
                  <Input value={agent.name} onChange={(e) => setAgent({ ...agent, name: e.target.value })} />
                </div>
                <div className="space-y-2">
                  <Label>System prompt</Label>
                  <Textarea rows={5} value={agent.system_prompt} onChange={(e) => setAgent({ ...agent, system_prompt: e.target.value })}
                    placeholder="Siz call markaz operatorisiz. Iliq, samimiy ohang…" />
                </div>
                <div className="space-y-2">
                  <Label>Greeting</Label>
                  <Input value={agent.greeting_text} onChange={(e) => setAgent({ ...agent, greeting_text: e.target.value })}
                    placeholder="Assalomu alaykum! Sizga qanday yordam beraman?" />
                </div>
                <div className="flex gap-3 pt-2">
                  <Button variant="outline" onClick={() => setStep(0)}>{t("common.back")}</Button>
                  <Button onClick={() => createAgent.mutate()} disabled={createAgent.isPending || !agent.name}>
                    {createAgent.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                    {t("common.save")}
                  </Button>
                </div>
              </CardContent>
            </>
          )}

          {step === 2 && (
            <>
              <CardHeader>
                <CardTitle>{t("onboarding.done_title")}</CardTitle>
                <CardDescription>{t("onboarding.done_sub")}</CardDescription>
              </CardHeader>
              <CardContent>
                <Button className="w-full" onClick={() => nav("/app")}>{t("nav.dashboard")}</Button>
              </CardContent>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
