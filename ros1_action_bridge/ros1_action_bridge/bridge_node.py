import uuid

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient

from ros1_actionlib_msgs.msg import (
    GoalID,
    GoalStatus,
    GoalStatusArray
)

from tf2_web_republisher_msgs.msg import (
    Goal,
    TFSubscriptionGoal,
    TFSubscriptionFeedback,
    Feedback
)

from tf2_web_republisher_interfaces.action import TFSubscription


class Ros1ActionBridge(Node):

    def __init__(self):
        super().__init__('ros1_action_bridge')

        self.action_client = ActionClient(
            self,
            TFSubscription,
            '/tf2_web_republisher'
        )

        self.goal_sub = self.create_subscription(
            TFSubscriptionGoal,
            '/tf2_web_republisher/goal',
            self.goal_callback,
            10
        )

        '''qos = rclpy.qos.QoSProfile(
            depth=1,
            durability=rclpy.qos.QoSDurabilityPolicy.TRANSIENT_LOCAL,
            reliability=rclpy.qos.QoSReliabilityPolicy.RELIABLE
        )'''
        
        self.status_pub = self.create_publisher(
            GoalStatusArray,
            '/tf2_web_republisher/status',
            10
        )
        self.feedback_pub = self.create_publisher(
            TFSubscriptionFeedback,
            '/tf2_web_republisher/feedback',
            10
        )

        self.goal_map = {}

        self.active_goal_id = GoalID()

        self.create_timer(0.5, self.publish_status)

        self.get_logger().info('ROS1 Action shim iniciado')

    def gen_goal_id(self):
        gid = GoalID()
        gid.stamp = self.get_clock().now().to_msg()
        gid.id = str(uuid.uuid4())
        return gid

    def goal_callback(self, msg):
        self.get_logger().info('Goal recebido')
        self.active_goal_id = self.gen_goal_id()

        self.get_logger().info(f'GoalID gerado: {self.active_goal_id.id}')

        '''goal = TFSubscriptionGoal()
        goal.goal.target_frame = msg.goal.target_frame
        goal.goal.source_frames = msg.goal.source_frames
        goal.goal.angular_thres = msg.goal.angular_thres
        goal.goal.trans_thres = msg.goal.trans_thres
        goal.goal.rate = msg.goal.rate
        goal.id = self.active_goal_id'''

        goal = TFSubscription.Goal()
        goal.target_frame = msg.goal.target_frame
        goal.source_frames = msg.goal.source_frames
        goal.angular_thres = msg.goal.angular_thres
        goal.trans_thres = msg.goal.trans_thres
        goal.rate = msg.goal.rate

        self.action_client.wait_for_server()
        self.action_client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback
        )

    def feedback_callback(self, feedback_msg):
        if not self.active_goal_id:
            return

        fb = TFSubscriptionFeedback()

        # header + status
        fb.header.stamp = self.get_clock().now().to_msg()
        fb.status.goal_id.id = self.active_goal_id.id
        fb.status.goal_id.stamp = self.active_goal_id.stamp
        fb.status.status = GoalStatus.ACTIVE

        # feedback real vindo do action ROS2
        ros2_fb = feedback_msg.feedback

        fb.feedback = Feedback()
        fb.feedback.transforms = ros2_fb.transforms

        self.feedback_pub.publish(fb)

    def publish_status(self):
        msg = GoalStatusArray()
        msg.header.stamp = self.get_clock().now().to_msg()

        if self.active_goal_id:
            st = GoalStatus()
            st.goal_id.id = self.active_goal_id.id
            st.goal_id.stamp = self.active_goal_id.stamp
            st.status = GoalStatus.ACTIVE
            msg.status_list.append(st)

        self.status_pub.publish(msg)

def main():
    rclpy.init()
    node = Ros1ActionBridge()
    rclpy.spin(node)
    rclpy.shutdown()
