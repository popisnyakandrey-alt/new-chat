import type { Metadata, Viewport } from 'next'
import { Geist, Geist_Mono } from 'next/font/google'
import './globals.css'

const geistSans = Geist({ subsets: ['latin'], variable: '--font-geist-sans' })
const geistMono = Geist_Mono({ subsets: ['latin'], variable: '--font-geist-mono' })

export const metadata: Metadata = {
  title: 'F-13 · bsl.by — дамп базы bslby_edoctor',
  description:
    'Разбор неаутентифицированной blind boolean SQL-инъекции в обработчике get_one_news: оракул ответа, схема 58 таблиц, выборка строк и рекомендации по устранению.',
}

export const viewport: Viewport = {
  themeColor: '#0a0d13',
  colorScheme: 'dark',
}

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ru" className={`${geistSans.variable} ${geistMono.variable} bg-background`}>
      <body className="font-sans antialiased">{children}</body>
    </html>
  )
}
