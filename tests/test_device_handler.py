import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Mock the entire archinstall module to avoid system dependencies
with patch.dict('sys.modules', {
    'parted': Mock(),
    'archinstall.lib.general': Mock(),
    'archinstall.lib.luks': Mock(),
    'archinstall.lib.output': Mock(),
    'archinstall.lib.utils.util': Mock(),
    'archinstall.lib.disk.utils': Mock(),
}):
    from archinstall.lib.disk.device_handler import DeviceHandler
    from archinstall.lib.models.device import (
        BDevice, DeviceModification, PartitionModification, 
        SubvolumeModification, ModificationStatus, PartitionType,
        FilesystemType, Size, Unit, PartitionFlag
    )
    from archinstall.lib.utils.util import is_subpath


class TestDetectPreMountedMods:
    """Test cases for the detect_pre_mounted_mods function"""

    @pytest.fixture
    def device_handler(self):
        """Create a DeviceHandler instance for testing"""
        with patch('archinstall.lib.disk.device_handler.DeviceHandler.load_devices'):
            handler = DeviceHandler()
            # Clear any existing devices to start with a clean state
            handler._devices = {}
            return handler

    @pytest.fixture
    def mock_bdevice(self):
        """Create a mock BDevice for testing"""
        mock_device = Mock(spec=BDevice)
        mock_device.disk.device.path = Path('/dev/sda')
        return mock_device

    @pytest.fixture
    def mock_partition_info(self):
        """Create a mock partition info for testing"""
        mock_info = Mock()
        mock_info.disk.device.path = Path('/dev/sda')
        mock_info.path = Path('/dev/sda1')
        mock_info.type = PartitionType.Primary
        mock_info.start = Mock()
        mock_info.length = Mock()
        mock_info.fs_type = FilesystemType.Ext4
        mock_info.partn = 1
        mock_info.partuuid = 'test-uuid'
        mock_info.uuid = 'test-uuid'
        mock_info.flags = []
        mock_info.mountpoints = []
        mock_info.btrfs_subvol_infos = []
        return mock_info

    def test_detect_pre_mounted_mods_empty_devices(self, device_handler):
        """Test detect_pre_mounted_mods with no devices"""
        result = device_handler.detect_pre_mounted_mods(Path('/mnt/test'))
        assert result == []

    def test_detect_pre_mounted_mods_no_matching_mountpoints(self, device_handler, mock_bdevice, mock_partition_info):
        """Test detect_pre_mounted_mods when no mountpoints match base_mountpoint"""
        # Setup partition info with mountpoint outside base_mountpoint
        mock_partition_info.mountpoints = [Path('/mnt/other')]
        
        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [mock_partition_info]

        result = device_handler.detect_pre_mounted_mods(Path('/mnt/test'))
        assert result == []

    def test_detect_pre_mounted_mods_single_partition(self, device_handler, mock_bdevice, mock_partition_info):
        """Test detect_pre_mounted_mods with single matching partition"""
        # Setup partition info with mountpoint inside base_mountpoint
        base_mountpoint = Path('/mnt/test')
        partition_mountpoint = Path('/mnt/test/root')
        mock_partition_info.mountpoints = [partition_mountpoint]
        
        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [mock_partition_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert isinstance(result[0], DeviceModification)
        assert result[0].device == mock_bdevice
        assert result[0].wipe is False
        assert len(result[0].partitions) == 1
        
        # Check that mountpoint was adjusted correctly
        partition = result[0].partitions[0]
        assert partition.mountpoint == Path('/root')  # Relative to base_mountpoint

    def test_detect_pre_mounted_mods_multiple_partitions_same_device(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods with multiple partitions on same device"""
        base_mountpoint = Path('/mnt/test')
        
        # Create two partition infos
        part1 = Mock()
        part1.disk.device.path = Path('/dev/sda')
        part1.path = Path('/dev/sda1')
        part1.type = PartitionType.Primary
        part1.start = Mock()
        part1.length = Mock()
        part1.fs_type = FilesystemType.Ext4
        part1.partn = 1
        part1.partuuid = 'uuid1'
        part1.uuid = 'uuid1'
        part1.flags = []
        part1.mountpoints = [Path('/mnt/test/root')]
        part1.btrfs_subvol_infos = []

        part2 = Mock()
        part2.disk.device.path = Path('/dev/sda')
        part2.path = Path('/dev/sda2')
        part2.type = PartitionType.Primary
        part2.start = Mock()
        part2.length = Mock()
        part2.fs_type = FilesystemType.Ext4
        part2.partn = 2
        part2.partuuid = 'uuid2'
        part2.uuid = 'uuid2'
        part2.flags = []
        part2.mountpoints = [Path('/mnt/test/home')]
        part2.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part1, part2]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1  # One device
        assert len(result[0].partitions) == 2  # Two partitions
        
        # Check mountpoint adjustments
        assert result[0].partitions[0].mountpoint == Path('/root')
        assert result[0].partitions[1].mountpoint == Path('/home')

    def test_detect_pre_mounted_mods_multiple_devices(self, device_handler):
        """Test detect_pre_mounted_mods with multiple devices"""
        base_mountpoint = Path('/mnt/test')
        
        # Create two devices
        device1 = Mock(spec=BDevice)
        device1.disk.device.path = Path('/dev/sda')
        
        device2 = Mock(spec=BDevice)
        device2.disk.device.path = Path('/dev/sdb')
        
        # Create partition infos for each device
        part1 = Mock()
        part1.disk.device.path = Path('/dev/sda')
        part1.path = Path('/dev/sda1')
        part1.type = PartitionType.Primary
        part1.start = Mock()
        part1.length = Mock()
        part1.fs_type = FilesystemType.Ext4
        part1.partn = 1
        part1.partuuid = 'uuid1'
        part1.uuid = 'uuid1'
        part1.flags = []
        part1.mountpoints = [Path('/mnt/test/root')]
        part1.btrfs_subvol_infos = []

        part2 = Mock()
        part2.disk.device.path = Path('/dev/sdb')
        part2.path = Path('/dev/sdb1')
        part2.type = PartitionType.Primary
        part2.start = Mock()
        part2.length = Mock()
        part2.fs_type = FilesystemType.Ext4
        part2.partn = 1
        part2.partuuid = 'uuid2'
        part2.uuid = 'uuid2'
        part2.flags = []
        part2.mountpoints = [Path('/mnt/test/home')]
        part2.btrfs_subvol_infos = []

        device1.partition_infos = [part1]
        device2.partition_infos = [part2]
        
        # Add devices to handler
        device_handler._devices[Path('/dev/sda')] = device1
        device_handler._devices[Path('/dev/sdb')] = device2

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 2  # Two devices
        
        # Check device paths
        device_paths = [mod.device.device_info.path for mod in result]
        assert Path('/dev/sda') in device_paths
        assert Path('/dev/sdb') in device_paths

    def test_detect_pre_mounted_mods_btrfs_subvolumes(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods with BTRFS subvolumes"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with BTRFS subvolumes
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Btrfs
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = []
        part_info.mountpoints = []  # No direct mountpoint
        part_info.btrfs_subvol_infos = []

        # Create mock subvolume info
        subvol_info = Mock()
        subvol_info.name = 'root'
        subvol_info.mountpoint = Path('/mnt/test/root')
        part_info.btrfs_subvol_infos = [subvol_info]

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        assert partition.mountpoint is None  # Main partition has no mountpoint
        
        # Check subvolume mountpoint adjustment
        assert len(partition.btrfs_subvols) == 1
        assert partition.btrfs_subvols[0].mountpoint == Path('/root')

    def test_detect_pre_mounted_mods_mixed_mountpoints(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods with mixed partition and subvolume mountpoints"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with both direct mountpoint and subvolumes
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Btrfs
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = []
        part_info.mountpoints = [Path('/mnt/test/data')]  # Direct mountpoint
        part_info.btrfs_subvol_infos = []

        # Create mock subvolume info
        subvol_info = Mock()
        subvol_info.name = 'home'
        subvol_info.mountpoint = Path('/mnt/test/home')
        part_info.btrfs_subvol_infos = [subvol_info]

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        # Main partition mountpoint should be adjusted
        assert partition.mountpoint == Path('/data')
        
        # Subvolume mountpoint should also be adjusted
        assert len(partition.btrfs_subvols) == 1
        assert partition.btrfs_subvols[0].mountpoint == Path('/home')

    def test_detect_pre_mounted_mods_nested_mountpoints(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods with deeply nested mountpoints"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with nested mountpoint
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Ext4
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = []
        part_info.mountpoints = [Path('/mnt/test/var/log')]  # Nested mountpoint
        part_info.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        # Mountpoint should be adjusted to relative path
        assert partition.mountpoint == Path('/var/log')

    def test_detect_pre_mounted_mods_no_mountpoint_partition(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods with partition that has no mountpoint"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with no mountpoint
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Ext4
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = []
        part_info.mountpoints = []  # No mountpoint
        part_info.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        # Partition with no mountpoint should not be included
        assert result == []

    def test_detect_pre_mounted_mods_partition_flags(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods preserves partition flags"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with flags
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Ext4
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = [PartitionFlag.BOOT, PartitionFlag.ESP]  # With flags
        part_info.mountpoints = [Path('/mnt/test/boot')]
        part_info.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        # Flags should be preserved
        assert PartitionFlag.BOOT in partition.flags
        assert PartitionFlag.ESP in partition.flags

    def test_detect_pre_mounted_mods_partition_metadata(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods preserves partition metadata"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with metadata
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Ext4
        part_info.partn = 1
        part_info.partuuid = 'test-partuuid'
        part_info.uuid = 'test-uuid'
        part_info.flags = []
        part_info.mountpoints = [Path('/mnt/test/root')]
        part_info.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        # Metadata should be preserved
        assert partition.partuuid == 'test-partuuid'
        assert partition.uuid == 'test-uuid'
        assert partition.partn == 1
        assert partition.fs_type == FilesystemType.Ext4

    def test_detect_pre_mounted_mods_device_wipe_false(self, device_handler, mock_bdevice, mock_partition_info):
        """Test detect_pre_mounted_mods sets device wipe to False"""
        base_mountpoint = Path('/mnt/test')
        mock_partition_info.mountpoints = [Path('/mnt/test/root')]
        
        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [mock_partition_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        # Device should have wipe=False for pre-mounted configs
        assert result[0].wipe is False

    def test_detect_pre_mounted_mods_break_after_first_match(self, device_handler, mock_bdevice):
        """Test detect_pre_mounted_mods breaks after first matching mountpoint per partition"""
        base_mountpoint = Path('/mnt/test')
        
        # Create partition info with multiple mountpoints
        part_info = Mock()
        part_info.disk.device.path = Path('/dev/sda')
        part_info.path = Path('/dev/sda1')
        part_info.type = PartitionType.Primary
        part_info.start = Mock()
        part_info.length = Mock()
        part_info.fs_type = FilesystemType.Ext4
        part_info.partn = 1
        part_info.partuuid = 'uuid1'
        part_info.uuid = 'uuid1'
        part_info.flags = []
        # Multiple mountpoints, first one should be used
        part_info.mountpoints = [
            Path('/mnt/test/root'),  # First match
            Path('/mnt/test/root/var'),  # Second match (should be ignored)
            Path('/mnt/test/root/home')   # Third match (should be ignored)
        ]
        part_info.btrfs_subvol_infos = []

        # Add device to handler
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [part_info]

        result = device_handler.detect_pre_mounted_mods(base_mountpoint)
        
        assert len(result) == 1
        assert len(result[0].partitions) == 1
        
        partition = result[0].partitions[0]
        # Only first matching mountpoint should be used
        assert partition.mountpoint == Path('/root')

    def test_detect_pre_mounted_mods_base_mountpoint_edge_cases(self, device_handler, mock_bdevice, mock_partition_info):
        """Test detect_pre_mounted_mods with edge case base mountpoints"""
        # Test with root mountpoint
        mock_partition_info.mountpoints = [Path('/')]
        device_handler._devices[Path('/dev/sda')] = mock_bdevice
        mock_bdevice.partition_infos = [mock_partition_info]

        result = device_handler.detect_pre_mounted_mods(Path('/'))
        assert len(result) == 1
        assert result[0].partitions[0].mountpoint == Path('/')

        # Test with relative path
        device_handler._devices = {}
        mock_partition_info.mountpoints = [Path('/mnt/test/root')]
        device_handler._devices[Path('/dev/sda')] = mock_bdevice

        result = device_handler.detect_pre_mounted_mods(Path('mnt/test'))
        assert len(result) == 1
        assert result[0].partitions[0].mountpoint == Path('/root')


class TestIsSubpathUtility:
    """Test cases for the is_subpath utility function"""

    def test_is_subpath_true_cases(self):
        """Test is_subpath returns True for valid subpaths"""
        assert is_subpath(Path('/mnt/test/root'), Path('/mnt/test')) is True
        assert is_subpath(Path('/mnt/test/root/var'), Path('/mnt/test')) is True
        assert is_subpath(Path('/mnt/test'), Path('/mnt/test')) is True
        assert is_subpath(Path('relative/path'), Path('relative')) is True

    def test_is_subpath_false_cases(self):
        """Test is_subpath returns False for non-subpaths"""
        assert is_subpath(Path('/mnt/test'), Path('/mnt/other')) is False
        assert is_subpath(Path('/mnt/test'), Path('/mnt/test/root')) is False
        assert is_subpath(Path('/mnt/test'), Path('/other/path')) is False

    def test_is_subpath_edge_cases(self):
        """Test is_subpath with edge cases"""
        # Root paths
        assert is_subpath(Path('/'), Path('/')) is True
        assert is_subpath(Path('/mnt'), Path('/')) is True
        
        # Empty paths
        assert is_subpath(Path(''), Path('')) is True
        assert is_subpath(Path('sub'), Path('')) is True
        
        # Relative paths
        assert is_subpath(Path('a/b'), Path('a')) is True
        assert is_subpath(Path('a'), Path('a/b')) is False
