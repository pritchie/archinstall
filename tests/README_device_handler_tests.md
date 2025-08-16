# Device Handler Tests

This directory contains comprehensive tests for the `detect_pre_mounted_mods` function from the `DeviceHandler` class.

## Test Files

### `test_device_handler_logic.py`
A comprehensive test suite that validates the core logic of the `detect_pre_mounted_mods` function without requiring the full archinstall system dependencies.

## Test Coverage

### 1. `test_is_subpath_logic()`
Tests the `is_subpath` utility function that determines if one path is a subpath of another.

**Test Cases:**
- Valid subpaths (e.g., `/mnt/test/root` is subpath of `/mnt/test`)
- Non-subpaths (e.g., `/mnt/test` is not subpath of `/mnt/other`)
- Edge cases (root paths, empty paths, relative paths)

### 2. `test_mountpoint_adjustment_logic()`
Tests the mountpoint adjustment logic that converts absolute mountpoints to relative paths.

**Test Cases:**
- Basic path adjustment (`/mnt/test/root` → `/root`)
- Nested path adjustment (`/mnt/test/var/log` → `/var/log`)
- Root mountpoint handling (`/` → `/`)
- Relative path handling
- Edge case: mountpoint equals base mountpoint

### 3. `test_partition_filtering_logic()`
Tests the partition filtering logic that identifies partitions with mountpoints inside the base mountpoint.

**Test Cases:**
- Multiple partitions on same device
- Partitions with multiple mountpoints (only first match used)
- Partitions outside base mountpoint (filtered out)
- Preservation of partition metadata and flags

### 4. `test_btrfs_subvolume_handling()`
Tests BTRFS subvolume mountpoint adjustment logic.

**Test Cases:**
- Subvolume mountpoint adjustment
- Handling of subvolumes without mountpoints
- Multiple subvolumes on same partition

### 5. `test_device_grouping_logic()`
Tests the logic that groups partitions by device.

**Test Cases:**
- Multiple partitions on same device
- Multiple devices with partitions
- Correct grouping and association

### 6. `test_edge_cases()`
Tests various edge cases and error conditions.

**Test Cases:**
- Empty mountpoints list
- Multiple mountpoints with only some matching
- Mountpoint at exact base path
- Break after first match behavior

### 7. `test_mountpoint_relative_calculation()`
Tests the relative mountpoint calculation logic.

**Test Cases:**
- Same mountpoint and base
- Subdirectory mountpoints
- Nested subdirectory mountpoints
- Root base mountpoint
- Relative path handling

## Key Functionality Tested

### Mountpoint Detection
- Identifies partitions with mountpoints inside the base mountpoint
- Handles nested mountpoint structures
- Supports both absolute and relative base paths

### Path Adjustment
- Converts absolute mountpoints to relative paths
- Handles BTRFS subvolume mountpoints
- Preserves path structure during conversion

### Partition Processing
- Filters partitions by mountpoint location
- Preserves partition metadata (UUIDs, flags, types)
- Groups partitions by device correctly

### BTRFS Support
- Handles BTRFS subvolumes without direct mountpoints
- Adjusts subvolume mountpoints correctly
- Supports complex BTRFS structures

### Edge Case Handling
- Empty mountpoint lists
- Multiple matching mountpoints (uses first)
- Exact path matches
- Root path handling

## Running the Tests

```bash
# Run all tests
python tests/test_device_handler_logic.py

# Run with pytest (if available)
python -m pytest tests/test_device_handler_logic.py -v
```

## Test Results

All tests pass successfully, validating that the core logic of `detect_pre_mounted_mods` works correctly for:

- ✅ Basic partition detection
- ✅ Mountpoint adjustment
- ✅ BTRFS subvolume handling
- ✅ Device grouping
- ✅ Edge cases and error conditions
- ✅ Cross-platform path handling (Windows/Linux)

## Notes

- Tests are designed to work cross-platform (Windows/Linux)
- Path separator differences are handled appropriately
- No system dependencies required (pure logic testing)
- Tests simulate the actual behavior of the real function

## Future Enhancements

These tests could be extended to include:

1. **LUKS Encryption Testing**: Test detection of encrypted partitions
2. **LVM Testing**: Test logical volume management scenarios
3. **Integration Testing**: Test with real device structures
4. **Performance Testing**: Test with large numbers of partitions
5. **Error Handling**: Test various error conditions and exceptions
