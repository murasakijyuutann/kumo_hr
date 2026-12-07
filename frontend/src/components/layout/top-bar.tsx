import { Bell, Search } from "lucide-react";

import { Input } from "@/components/ui/input";

import en from "../../../messages/en.json";

export function TopBar() {
  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-card px-5">
      <span className="text-xl font-bold text-foreground-strong">kumo</span>
      <div className="flex items-center gap-5">
        <div className="relative w-52">
          <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input placeholder={en.topBar.searchPeople} className="pl-8" />
        </div>
        <button type="button" aria-label={en.topBar.notifications} className="text-foreground">
          <Bell className="size-5" />
        </button>
        <div className="border-l border-border pl-4 text-sm">
          <span className="block font-semibold text-foreground-strong">
            {en.userMenu.placeholderName}
          </span>
          <span className="block text-xs text-muted-foreground">{en.userMenu.placeholderRole}</span>
        </div>
      </div>
    </header>
  );
}