type MenuSearchProps = {
  value: string;
  onChange: (value: string) => void;
};

export function MenuSearch({ value, onChange }: MenuSearchProps) {
  return (
    <div className="search-wrap">
      <label htmlFor="menu-search" className="screen-reader-only">
        Search menu
      </label>
      <input
        id="menu-search"
        type="search"
        className="search-input"
        placeholder="Search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        spellCheck={false}
        autoComplete="off"
        aria-label="Search menu items"
      />
    </div>
  );
}
