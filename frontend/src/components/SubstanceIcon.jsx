import { CigaretteOff, Package, Sparkles, Wind, WineOff } from "lucide-react";

// One icon per substance type, shared by the dashboard clocks and the settings.
// The matching colours are the .hero-<type> / .type-<type> classes in screens.css.
const ICONS = {
  cigarettes: CigaretteOff,
  vape: Wind,
  snus: Package,
  alcohol: WineOff,
  other: Sparkles,
};

function SubstanceIcon({ type, size = 18 }) {
  const Icon = ICONS[type] ?? Sparkles;
  return <Icon size={size} aria-hidden="true" />;
}

export default SubstanceIcon;
