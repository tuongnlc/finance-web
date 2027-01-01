import { NavLink } from 'react-router-dom'

const NAV_ITEMS = [
  { to: '/chatbot', label: 'Chatbot tài chính' },
  { to: '/tin-tuc', label: 'Tin tức thị trường' },
]

function Navbar() {
  return (
    <nav className="flex h-14 items-center justify-end gap-6 bg-transparent px-6">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          className={({ isActive }) =>
            `text-sm font-medium transition-colors ${
              isActive
                ? 'text-violet-600 dark:text-violet-400'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white'
            }`
          }
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  )
}

export default Navbar
