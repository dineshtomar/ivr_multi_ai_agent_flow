export function Footer() {
  return (
    <footer className="w-full py-4 px-4 border-t border-gray-200 dark:border-gray-700 bg-white/80 dark:bg-gray-900/80 backdrop-blur-sm">
      <div className="max-w-7xl mx-auto text-center">
        <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">
          This Playwright agent has been made in India with ❤️ by{' '}
          <a
            href="https://www.crownstack.com/"
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 dark:text-blue-400 hover:underline font-medium"
          >
            Crownstack Technologies
          </a>
        </p>
        <p className="text-xs text-gray-500 dark:text-gray-500">
          <a
            href="https://www.quicklabs.in/"
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 dark:text-blue-400 hover:underline font-medium"
          >
            QuickLabs
          </a>{' '}
          is an initiative by Crownstack where we focus on building scalable and customized products for businesses.
        </p>
      </div>
    </footer>
  )
}
