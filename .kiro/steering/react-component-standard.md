---
inclusion: fileMatch
fileMatchPattern: ['**/*.tsx', '**/*.ts', '**/*.jsx', '**/*.js']
---

# React Component Standards

## Component Structure

### Functional Components
- Use functional components with hooks exclusively
- Define components with arrow functions for consistency
- Export components as default when they're the primary export
- Use named exports for utility functions and types

```tsx
// Good
const AgentFeed: React.FC<AgentFeedProps> = ({ agents, onSelect }) => {
  // Component logic
};

export default AgentFeed;
```

### Props and Types
- Always define TypeScript interfaces for component props
- Use descriptive prop names that indicate purpose
- Provide default values for optional props
- Co-locate prop interfaces with components

```tsx
interface MetricsPanelProps {
  metrics: SystemMetrics;
  refreshInterval?: number;
  onRefresh?: () => void;
}

const MetricsPanel: React.FC<MetricsPanelProps> = ({ 
  metrics, 
  refreshInterval = 5000,
  onRefresh 
}) => {
  // Component implementation
};
```

## State Management

### Local State
- Use `useState` for component-local state
- Use `useReducer` for complex state logic with multiple sub-values
- Keep state as close to where it's used as possible
- Avoid prop drilling - lift state only when necessary

### Side Effects
- Use `useEffect` for side effects (data fetching, subscriptions)
- Always specify dependency arrays
- Clean up subscriptions and timers in effect cleanup functions
- Separate concerns into multiple effects rather than one large effect

```tsx
useEffect(() => {
  const interval = setInterval(() => {
    fetchMetrics();
  }, refreshInterval);

  return () => clearInterval(interval);
}, [refreshInterval]);
```

### Custom Hooks
- Extract reusable logic into custom hooks
- Prefix custom hooks with "use"
- Return arrays for multiple values, objects for named returns
- Document hook behavior and dependencies

## Styling

### Tailwind CSS
- Use Tailwind utility classes for styling
- Group related utilities logically (layout, spacing, colors, typography)
- Extract repeated patterns into components rather than @apply
- Use semantic color names from theme configuration

```tsx
// Good
<div className="flex items-center gap-4 p-4 bg-gray-900 rounded-lg">
  <StatusIndicator status={status} />
  <span className="text-sm font-medium text-gray-100">{label}</span>
</div>
```

### Conditional Styling
- Use template literals for conditional classes
- Consider using `clsx` or `classnames` for complex conditions
- Keep conditional logic readable

```tsx
<button 
  className={`px-4 py-2 rounded ${
    isActive ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300'
  }`}
>
  {label}
</button>
```

## Performance

### Memoization
- Use `React.memo` for expensive components that receive stable props
- Use `useMemo` for expensive computations
- Use `useCallback` for functions passed to memoized children
- Don't over-optimize - profile before memoizing

```tsx
const ExpensiveList = React.memo<ListProps>(({ items, onItemClick }) => {
  const sortedItems = useMemo(() => 
    items.sort((a, b) => a.priority - b.priority),
    [items]
  );

  const handleClick = useCallback((id: string) => {
    onItemClick(id);
  }, [onItemClick]);

  return <>{/* Render sorted items */}</>;
});
```

### Lazy Loading
- Use `React.lazy` and `Suspense` for code splitting
- Lazy load routes and heavy components
- Provide meaningful loading states

### Virtual Scrolling
- Implement virtual scrolling for large lists (agent feeds, logs)
- Use libraries like react-window or react-virtualized
- Maintain scroll position on updates

## Data Fetching

### API Integration
- Use async/await for API calls
- Handle loading, error, and success states explicitly
- Implement proper error boundaries
- Use the `api.ts` utility for consistent HTTP client usage

```tsx
const [data, setData] = useState<AgentData | null>(null);
const [loading, setLoading] = useState(true);
const [error, setError] = useState<Error | null>(null);

useEffect(() => {
  const fetchData = async () => {
    try {
      setLoading(true);
      const response = await api.get('/agents');
      setData(response.data);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  };

  fetchData();
}, []);
```

### Real-time Updates
- Use Server-Sent Events (SSE) for live data streams
- Implement reconnection logic for dropped connections
- Clean up event sources on unmount
- Throttle rapid updates to prevent UI thrashing

## Component Organization

### File Structure
```
components/
├── AgentFeed/
│   ├── AgentFeed.tsx       # Main component
│   ├── AgentCard.tsx       # Sub-component
│   └── types.ts            # Shared types
```

### Component Composition
- Break down large components into smaller, focused pieces
- Keep components under 200 lines when possible
- Use composition over prop drilling
- Create container/presentational component separation when beneficial

### Naming Conventions
- PascalCase for component names and files
- camelCase for functions, variables, and props
- UPPER_SNAKE_CASE for constants
- Descriptive names that indicate purpose

## Accessibility

### Semantic HTML
- Use semantic HTML elements (`<button>`, `<nav>`, `<main>`)
- Provide `aria-label` for icon-only buttons
- Use proper heading hierarchy
- Ensure keyboard navigation works correctly

### Interactive Elements
- All interactive elements must be keyboard accessible
- Provide focus indicators
- Use appropriate ARIA attributes
- Test with screen readers when possible

## Error Handling

### Error Boundaries
- Wrap major sections in error boundaries
- Provide user-friendly error messages
- Log errors for debugging
- Offer recovery actions when possible

### Validation
- Validate user input before submission
- Provide immediate feedback on errors
- Use clear, actionable error messages

## Testing Considerations

### Component Design
- Design components to be testable
- Avoid tight coupling to external services
- Use dependency injection for services
- Keep business logic separate from presentation

### Test-Friendly Patterns
- Use data-testid attributes for test selectors
- Avoid relying on implementation details
- Make async behavior predictable
- Provide clear component contracts through props

## Studio Governor Specific

### WebContainer Integration
- Use the `useWebContainer` hook for container operations
- Handle container initialization states
- Implement proper cleanup for container resources
- Throttle file system operations using the Throttler utility

### Terminal Components
- Use xterm.js for terminal emulation
- Implement proper terminal lifecycle management
- Handle terminal resize events
- Provide clear visual feedback for command execution

### Agent Communication
- Use the agent-source.ts utilities for SSE connections
- Implement reconnection logic for dropped agent connections
- Display agent status clearly in the UI
- Handle agent errors gracefully with user feedback

### Code Quality
- Use ESLint and Prettier for consistent formatting
- Follow the project's TypeScript configuration
- Write unit tests with React Testing Library
- Implement proper accessibility attributes (WCAG 2.1 AA minimum)
