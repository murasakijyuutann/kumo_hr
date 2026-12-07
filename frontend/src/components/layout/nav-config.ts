import type en from "../../../messages/en.json";

export type NavKey = keyof (typeof en)["nav"];

export type NavItem = { href: string; labelKey: NavKey };

// Each inner array is one group in the sidebar, separated by a divider.
export const navSections: NavItem[][] = [
  [
    { href: "/dashboard", labelKey: "dashboard" },
    { href: "/people", labelKey: "people" },
  ],
  [
    { href: "/time-tracking", labelKey: "timeTracking" },
    { href: "/time-off", labelKey: "timeOff" },
    { href: "/travel", labelKey: "travel" },
    { href: "/reports", labelKey: "reports" },
  ],
  [
    { href: "/payslips", labelKey: "payslips" },
    { href: "/settings", labelKey: "settings" },
    { href: "/help", labelKey: "help" },
  ],
];