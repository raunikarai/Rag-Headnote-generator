export default function Navbar() {
  return (
    <nav className="flex items-center justify-between border-b border-slate-200 bg-white p-4">
      <div>
        {/* Can be used for breadcrumbs or page titles */}
      </div>
      <div className="flex items-center space-x-4">
        <p className="text-sm">User Name</p>
        <div className="h-8 w-8 rounded-full bg-slate-300"></div>
      </div>
    </nav>
  );
}