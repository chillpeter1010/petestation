export default defineNuxtConfig({
  buildDir: process.env.NUXT_BUILD_DIR || '.nuxt',
  modules: ['@pinia/nuxt'],
  // Avoid injecting the development component tracer into lazy page modules.
  devtools: { componentInspector: false },
  app: { head: { link: [{rel:'icon',type:'image/png',href:'/brand/dapeter-logo.png'}] } },
  css: ['~/assets/css/main.css'],
  components: [
    {
      path: '~/components',
      extensions: ['vue'],
      pathPrefix: false
    }
  ],
  typescript: {
    strict: true
  },
  experimental: {
    appManifest: false
  },
  vite: {
    // Discover the lazy plaza and player-report dependencies together. Otherwise
    // Vite can replace the dependency URLs while the first navigation is loading.
    optimizeDeps: {
      include: [
        '@lucide/vue', 'reka-ui', '@dimforge/rapier3d-compat', 'three',
        'three/addons/loaders/GLTFLoader.js', 'three/addons/utils/SkeletonUtils.js',
        'three/addons/utils/BufferGeometryUtils.js', 'three/addons/controls/OrbitControls.js',
        'three/examples/jsm/controls/OrbitControls.js'
      ]
    },
    server: {
      allowedHosts: ['.trycloudflare.com', '.localhost.run', '.lhr.life']
    }
  },
  runtimeConfig: {
    apiInternalBase: process.env.NUXT_API_INTERNAL_BASE || 'http://127.0.0.1:8000/api',
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || '/api'
    }
  }
})
