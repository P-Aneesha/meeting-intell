import { Link } from "react-router-dom";
// Brand mark + name, same as the sidebar but for light pages (login, sign-up).
function Logo({ to = "/login", className = "" }) {
  return (
    <Link to={to} className={`flex items-center ${className}`} aria-label="Athenura">
      <img
        src="/Athenura.png"
        alt="Athenura"
        className="h-12 w-auto max-w-[220px] object-contain"
      />
    </Link>
  );
}

export default Logo;
