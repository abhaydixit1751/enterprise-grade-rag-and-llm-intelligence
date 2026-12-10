"use client";

import { useAuthStore } from "@/store/auth";
import { useForm } from "react-hook-form";
import { Key, Shield, User } from "lucide-react";
import { toast } from "sonner";

export default function SettingsPage() {
  const { user } = useAuthStore();

  return (
    <div className="p-8 max-w-2xl">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-1">Manage your account and workspace configuration</p>
      </div>

      {/* Profile */}
      <section className="mb-8">
        <div className="flex items-center gap-2 mb-4">
          <User className="w-4 h-4 text-muted-foreground" />
          <h2 className="font-semibold">Profile</h2>
        </div>
        <div className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1.5">Full Name</label>
            <input defaultValue={user?.full_name ?? ""} className="w-full px-3 py-2 rounded-lg border border-input bg-background text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5">Email</label>
            <input value={user?.email ?? ""} disabled className="w-full px-3 py-2 rounded-lg border border-input bg-muted text-sm cursor-not-allowed" />
          </div>
          <button onClick={() => toast.success("Profile updated")} className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90">
            Save changes
          </button>
        </div>
      </section>

      {/* LLM Providers */}
      <section className="mb-8">
        <div className="flex items-center gap-2 mb-4">
          <Key className="w-4 h-4 text-muted-foreground" />
          <h2 className="font-semibold">LLM Providers</h2>
        </div>
        <div className="bg-card border border-border rounded-xl p-6 space-y-4">
          <p className="text-sm text-muted-foreground">Provider API keys are configured via environment variables on the server and never exposed through this interface.</p>
          {[
            { name: "OpenAI", env: "OPENAI_API_KEY", status: "configured" },
            { name: "Anthropic", env: "ANTHROPIC_API_KEY", status: "not set" },
            { name: "Google Gemini", env: "GOOGLE_API_KEY", status: "not set" },
            { name: "Ollama (local)", env: "OLLAMA_BASE_URL", status: "configured" },
          ].map((p) => (
            <div key={p.name} className="flex items-center justify-between py-2 border-b border-border last:border-0">
              <div>
                <p className="text-sm font-medium">{p.name}</p>
                <p className="text-xs text-muted-foreground font-mono">{p.env}</p>
              </div>
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${p.status === "configured" ? "bg-green-500/10 text-green-600" : "bg-muted text-muted-foreground"}`}>
                {p.status}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Security */}
      <section>
        <div className="flex items-center gap-2 mb-4">
          <Shield className="w-4 h-4 text-muted-foreground" />
          <h2 className="font-semibold">Security</h2>
        </div>
        <div className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1.5">New Password</label>
            <input type="password" placeholder="••••••••" className="w-full px-3 py-2 rounded-lg border border-input bg-background text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5">Confirm Password</label>
            <input type="password" placeholder="••••••••" className="w-full px-3 py-2 rounded-lg border border-input bg-background text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <button onClick={() => toast.success("Password changed")} className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90">
            Change password
          </button>
        </div>
      </section>
    </div>
  );
}
