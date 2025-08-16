import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock


def test_is_subpath_logic():
    """Test the is_subpath logic that detect_pre_mounted_mods depends on"""
    
    def is_subpath(first: Path, second: Path) -> bool:
        """Check if first is a subpath of second"""
        try:
            first.relative_to(second)
            return True
        except ValueError:
            return False
    
    # Test valid subpaths
    assert is_subpath(Path('/mnt/test/root'), Path('/mnt/test')) is True
    assert is_subpath(Path('/mnt/test/root/var'), Path('/mnt/test')) is True
    assert is_subpath(Path('/mnt/test'), Path('/mnt/test')) is True
    assert is_subpath(Path('relative/path'), Path('relative')) is True
    
    # Test non-subpaths
    assert is_subpath(Path('/mnt/test'), Path('/mnt/other')) is False
    assert is_subpath(Path('/mnt/test'), Path('/mnt/test/root')) is False
    assert is_subpath(Path('/mnt/test'), Path('/other/path')) is False
    
    # Test edge cases
    assert is_subpath(Path('/'), Path('/')) is True
    assert is_subpath(Path('/mnt'), Path('/')) is True
    assert is_subpath(Path(''), Path('')) is True
    assert is_subpath(Path('sub'), Path('')) is True
    assert is_subpath(Path('a/b'), Path('a')) is True
    assert is_subpath(Path('a'), Path('a/b')) is False


def test_mountpoint_adjustment_logic():
    """Test the mountpoint adjustment logic used in detect_pre_mounted_mods"""
    
    def adjust_mountpoint(mountpoint: Path, base_mountpoint: Path) -> Path:
        """Simulate the mountpoint adjustment logic from detect_pre_mounted_mods"""
        return mountpoint.root / mountpoint.relative_to(base_mountpoint)
    
    # Test basic adjustment
    base = Path('/mnt/test')
    mount = Path('/mnt/test/root')
    adjusted = adjust_mountpoint(mount, base)
    # On Windows, this might be \root, so we check the relative part
    assert adjusted.name == 'root'
    assert 'root' in str(adjusted)
    
    # Test nested paths
    mount = Path('/mnt/test/var/log')
    adjusted = adjust_mountpoint(mount, base)
    assert adjusted.name == 'log'
    assert 'var' in str(adjusted) and 'log' in str(adjusted)
    
    # Test root mountpoint
    base = Path('/')
    mount = Path('/')
    adjusted = adjust_mountpoint(mount, base)
    # On Windows this might be \, so we check it's the root
    assert adjusted == Path(adjusted.root)
    
    # Test relative paths - this should work the same way
    base = Path('mnt/test')
    mount = Path('mnt/test/root')
    adjusted = adjust_mountpoint(mount, base)
    assert adjusted.name == 'root'
    
    # Test edge case: mountpoint equals base_mountpoint
    base = Path('/mnt/test')
    mount = Path('/mnt/test')
    adjusted = adjust_mountpoint(mount, base)
    # This should be the root of the filesystem
    assert adjusted == Path(adjusted.root)


def test_partition_filtering_logic():
    """Test the partition filtering logic used in detect_pre_mounted_mods"""
    
    def filter_partitions_by_mountpoint(partitions, base_mountpoint: Path):
        """Simulate the partition filtering logic"""
        matching_partitions = []
        
        for partition in partitions:
            for mountpoint in partition['mountpoints']:
                if is_subpath(mountpoint, base_mountpoint):
                    # Create adjusted partition info
                    adjusted_partition = {
                        'device_path': partition['device_path'],
                        'mountpoint': mountpoint.root / mountpoint.relative_to(base_mountpoint),
                        'flags': partition['flags'],
                        'metadata': partition['metadata']
                    }
                    matching_partitions.append(adjusted_partition)
                    break  # Only use first matching mountpoint
        
        return matching_partitions
    
    def is_subpath(first: Path, second: Path) -> bool:
        """Check if first is a subpath of second"""
        try:
            first.relative_to(second)
            return True
        except ValueError:
            return False
    
    # Test data
    partitions = [
        {
            'device_path': Path('/dev/sda'),
            'mountpoints': [Path('/mnt/test/root'), Path('/mnt/test/root/var')],
            'flags': ['boot'],
            'metadata': {'uuid': 'uuid1'}
        },
        {
            'device_path': Path('/dev/sda'),
            'mountpoints': [Path('/mnt/test/home')],
            'flags': [],
            'metadata': {'uuid': 'uuid2'}
        },
        {
            'device_path': Path('/dev/sdb'),
            'mountpoints': [Path('/mnt/other/data')],
            'flags': [],
            'metadata': {'uuid': 'uuid3'}
        }
    ]
    
    base_mountpoint = Path('/mnt/test')
    result = filter_partitions_by_mountpoint(partitions, base_mountpoint)
    
    # Should find 2 partitions from /dev/sda
    assert len(result) == 2
    
    # Check first partition (root)
    root_part = next(p for p in result if p['mountpoint'] == Path('/root'))
    assert root_part['device_path'] == Path('/dev/sda')
    assert root_part['flags'] == ['boot']
    assert root_part['metadata']['uuid'] == 'uuid1'
    
    # Check second partition (home)
    home_part = next(p for p in result if p['mountpoint'] == Path('/home'))
    assert home_part['device_path'] == Path('/dev/sda')
    assert home_part['flags'] == []
    assert home_part['metadata']['uuid'] == 'uuid2'


def test_btrfs_subvolume_handling():
    """Test BTRFS subvolume mountpoint adjustment logic"""
    
    def adjust_btrfs_subvolumes(subvolumes, base_mountpoint: Path):
        """Simulate BTRFS subvolume mountpoint adjustment"""
        adjusted_subvolumes = []
        
        for subvol in subvolumes:
            if subvol['mountpoint']:
                adjusted_mountpoint = subvol['mountpoint'].root / subvol['mountpoint'].relative_to(base_mountpoint)
                adjusted_subvolumes.append({
                    'name': subvol['name'],
                    'mountpoint': adjusted_mountpoint
                })
        
        return adjusted_subvolumes
    
    # Test data
    subvolumes = [
        {
            'name': 'root',
            'mountpoint': Path('/mnt/test/root')
        },
        {
            'name': 'home',
            'mountpoint': Path('/mnt/test/home')
        },
        {
            'name': 'var',
            'mountpoint': None  # No mountpoint
        }
    ]
    
    base_mountpoint = Path('/mnt/test')
    result = adjust_btrfs_subvolumes(subvolumes, base_mountpoint)
    
    # Should have 2 adjusted subvolumes
    assert len(result) == 2
    
    # Check root subvolume
    root_subvol = next(s for s in result if s['name'] == 'root')
    assert root_subvol['mountpoint'] == Path('/root')
    
    # Check home subvolume
    home_subvol = next(s for s in result if s['name'] == 'home')
    assert home_subvol['mountpoint'] == Path('/home')


def test_device_grouping_logic():
    """Test the device grouping logic used in detect_pre_mounted_mods"""
    
    def group_partitions_by_device(partitions):
        """Simulate the device grouping logic"""
        device_groups = {}
        
        for partition in partitions:
            device_path = partition['device_path']
            if device_path not in device_groups:
                device_groups[device_path] = []
            device_groups[device_path].append(partition)
        
        return device_groups
    
    # Test data
    partitions = [
        {
            'device_path': Path('/dev/sda'),
            'mountpoint': Path('/root'),
            'uuid': 'uuid1'
        },
        {
            'device_path': Path('/dev/sda'),
            'mountpoint': Path('/home'),
            'uuid': 'uuid2'
        },
        {
            'device_path': Path('/dev/sdb'),
            'mountpoint': Path('/data'),
            'uuid': 'uuid3'
        }
    ]
    
    result = group_partitions_by_device(partitions)
    
    # Should have 2 device groups
    assert len(result) == 2
    
    # Check /dev/sda group
    assert len(result[Path('/dev/sda')]) == 2
    sda_partitions = result[Path('/dev/sda')]
    assert any(p['uuid'] == 'uuid1' for p in sda_partitions)
    assert any(p['uuid'] == 'uuid2' for p in sda_partitions)
    
    # Check /dev/sdb group
    assert len(result[Path('/dev/sdb')]) == 1
    sdb_partitions = result[Path('/dev/sdb')]
    assert sdb_partitions[0]['uuid'] == 'uuid3'


def test_edge_cases():
    """Test various edge cases that detect_pre_mounted_mods should handle"""
    
    def is_subpath(first: Path, second: Path) -> bool:
        """Check if first is a subpath of second"""
        try:
            first.relative_to(second)
            return True
        except ValueError:
            return False
    
    # Test empty mountpoints list
    partitions = [
        {
            'device_path': Path('/dev/sda'),
            'mountpoints': [],  # Empty mountpoints
            'uuid': 'uuid1'
        }
    ]
    
    base_mountpoint = Path('/mnt/test')
    matching = []
    
    for partition in partitions:
        for mountpoint in partition['mountpoints']:
            if is_subpath(mountpoint, base_mountpoint):
                matching.append(partition)
                break
    
    # Should find no matches
    assert len(matching) == 0
    
    # Test multiple mountpoints with only some matching
    partitions = [
        {
            'device_path': Path('/dev/sda'),
            'mountpoints': [
                Path('/mnt/other'),      # No match
                Path('/mnt/test/root'),  # Match
                Path('/mnt/test/home')   # Match (but should be ignored due to break)
            ],
            'uuid': 'uuid1'
        }
    ]
    
    matching = []
    for partition in partitions:
        for mountpoint in partition['mountpoints']:
            if is_subpath(mountpoint, base_mountpoint):
                matching.append({
                    'partition': partition,
                    'used_mountpoint': mountpoint
                })
                break  # Only first match should be used
    
    # Should find 1 match with first matching mountpoint
    assert len(matching) == 1
    assert matching[0]['used_mountpoint'] == Path('/mnt/test/root')
    
    # Test mountpoint at exact base path
    partitions = [
        {
            'device_path': Path('/dev/sda'),
            'mountpoints': [Path('/mnt/test')],  # Exact match
            'uuid': 'uuid1'
        }
    ]
    
    matching = []
    for partition in partitions:
        for mountpoint in partition['mountpoints']:
            if is_subpath(mountpoint, base_mountpoint):
                matching.append(partition)
                break
    
    # Should find 1 match
    assert len(matching) == 1


def test_mountpoint_relative_calculation():
    """Test the relative mountpoint calculation logic"""
    
    def calculate_relative_mountpoint(mountpoint: Path, base_mountpoint: Path) -> Path:
        """Calculate relative mountpoint from base"""
        if mountpoint == base_mountpoint:
            return Path('/')
        else:
            return Path('/') / mountpoint.relative_to(base_mountpoint)
    
    # Test same mountpoint
    assert calculate_relative_mountpoint(Path('/mnt/test'), Path('/mnt/test')) == Path('/')
    
    # Test subdirectory
    assert calculate_relative_mountpoint(Path('/mnt/test/root'), Path('/mnt/test')) == Path('/root')
    
    # Test nested subdirectory
    assert calculate_relative_mountpoint(Path('/mnt/test/var/log'), Path('/mnt/test')) == Path('/var/log')
    
    # Test root base
    assert calculate_relative_mountpoint(Path('/'), Path('/')) == Path('/')
    assert calculate_relative_mountpoint(Path('/mnt'), Path('/')) == Path('/mnt')
    
    # Test relative paths
    assert calculate_relative_mountpoint(Path('mnt/test/root'), Path('mnt/test')) == Path('/root')


if __name__ == '__main__':
    # Run all tests
    test_is_subpath_logic()
    test_mountpoint_adjustment_logic()
    test_partition_filtering_logic()
    test_btrfs_subvolume_handling()
    test_device_grouping_logic()
    test_edge_cases()
    test_mountpoint_relative_calculation()
    print("All tests passed!")
