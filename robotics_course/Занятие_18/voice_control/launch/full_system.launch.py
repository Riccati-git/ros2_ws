from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
import os

def generate_launch_description():
    # Объявление аргументов
    iam_token_arg = DeclareLaunchArgument(
        'iam_token',
        default_value=os.environ.get('IAM_TOKEN', ''),
        description='IAM token for Yandex Cloud'
    )

    folder_id_arg = DeclareLaunchArgument(
        'folder_id',
        default_value=os.environ.get('FOLDER_ID', ''),
        description='Folder ID for Yandex Cloud (required for user account)'
    )

    return LaunchDescription([
        iam_token_arg,
        folder_id_arg,

        # ASR
        Node(
            package='voice_control',
            executable='asr_node',
            name='asr',
            parameters=[{
                'iam_token': LaunchConfiguration('iam_token'),
                'folder_id': LaunchConfiguration('folder_id'),
                'language': 'ru-RU',
                'sample_rate': 8000
            }],
            output='screen'
        ),

        # TTS
        Node(
            package='voice_control',
            executable='tts_node',
            name='tts',
            parameters=[{
                'iam_token': LaunchConfiguration('iam_token'),
                'folder_id': LaunchConfiguration('folder_id'),
                'voice': 'alena',
                'speed': 1.0
            }],
            output='screen'
        ),

        # Command Processor
        Node(
            package='voice_control',
            executable='command_processor',
            name='command_processor',
            output='screen'
        ),

        # Mission Controller
        Node(
            package='voice_control',
            executable='mission_controller',
            name='mission_controller',
            output='screen'
        )
    ])
