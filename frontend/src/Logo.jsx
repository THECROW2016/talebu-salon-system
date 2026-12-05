export default function Logo({ className = "" }) {
  return <div role="img" aria-label="Talehu Beauty Parlour" className={`relative leading-none ${className}`}>
    <img src="/logo-ring.png" alt="" className="absolute inset-0 w-full h-full ring-spin" style={{ transformOrigin: "57.60% 50.00%" }} />
    <img src="/logo-text.png" alt="" className="relative block w-full h-auto" /></div>;
}
